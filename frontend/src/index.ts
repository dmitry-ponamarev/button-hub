/**
 * `button-hub-panel` — the custom element Home Assistant mounts for the
 * `button_hub` panel.
 *
 * Home Assistant sets two properties on it:
 *   - `hass`  — on every state update (must stay cheap);
 *   - `panel` — the panel info (kept, not used).
 *
 * Nothing in this module touches `window` / `document` / `customElements` at
 * import time, so the bundle can be imported in Node for a smoke test.
 */

import { ButtonHubApi } from "./api";
import { CaptureStore, renderCapture } from "./capture";
import { CopyDialog } from "./copy";
import { el, errorMessage, fill, focusableElements, type Child } from "./dom";
import { RuleEditor } from "./editor";
import { attachMatrixHandlers, flashMatrix, renderMatrix, ruleDisplayName } from "./matrix";
import { gestureLabel, makeT, pickLang, type Lang, type TFunction } from "./strings";
import { PANEL_STYLES } from "./styles";
import type {
  CapturedEvent,
  HassConnection,
  HomeAssistant,
  PanelContext,
  PanelInfo,
  Snapshot,
  SwitchEntity,
  Unsubscribe,
} from "./types";

export const PANEL_TAG = "button-hub-panel";

const CONFIRM_MS = 4000;

/** `HTMLElement` in a browser; an empty class in Node so the module can be imported. */
const BaseElement: typeof HTMLElement =
  typeof HTMLElement !== "undefined" ? HTMLElement : (class {} as unknown as typeof HTMLElement);

export class ButtonHubPanel extends BaseElement {
  private _hass: HomeAssistant | null = null;
  private _panel: PanelInfo | null = null;
  private _connection: HassConnection | null = null;
  private _unsubscribe: Unsubscribe | null = null;
  private _subToken = 0;
  private _loadToken = 0;
  private _snapshot: Snapshot | null = null;
  private _loading = false;
  private _error: string | null = null;
  private _captureError: string | null = null;
  private readonly _capture = new CaptureStore();
  private _lang: Lang = "en";
  private _t: TFunction = makeT("en");
  private _canWrite = false;
  private _logOpen = false;

  private readonly _headerEl: HTMLElement;
  private readonly _captureEl: HTMLElement;
  private readonly _contentEl: HTMLElement;
  private readonly _problemsEl: HTMLElement;
  private readonly _overlayHost: HTMLElement;
  private readonly _editor: RuleEditor;
  private readonly _copy: CopyDialog;

  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.append(el("style", { text: PANEL_STYLES }));
    this._headerEl = el("header", { class: "card" });
    this._captureEl = el("section", { class: "card" });
    this._contentEl = el("section", { class: "card" });
    this._problemsEl = el("section", { class: "card" });
    this._overlayHost = el("div", { class: "overlay-host" });
    root.append(
      el("div", { class: "panel" }, this._headerEl, this._captureEl, this._contentEl, this._problemsEl),
      this._overlayHost,
    );

    const context = this._createContext();
    this._editor = new RuleEditor(this._overlayHost, context);
    this._copy = new CopyDialog(this._overlayHost, context);

    attachMatrixHandlers(this._contentEl, {
      onCell: (entityId, gesture) => this._openEditor(entityId, gesture),
    });
    this._capture.subscribe((event) => this._onCapture(event));
    this._overlayHost.addEventListener("keydown", (event) => this._onOverlayKeydown(event));
    this._renderAll();
  }

  /* ---- properties set by Home Assistant ---- */

  get hass(): HomeAssistant | null {
    return this._hass;
  }

  set hass(hass: HomeAssistant) {
    this._hass = hass;
    if (this.isConnected) this._onHassUpdate();
  }

  get panel(): PanelInfo | null {
    return this._panel;
  }

  set panel(panel: PanelInfo) {
    this._panel = panel;
  }

  connectedCallback(): void {
    // The element may have been created before this module was evaluated:
    // then `hass` / `panel` are own properties that hide the accessors.
    this._upgradeProperty("hass");
    this._upgradeProperty("panel");
    if (this._hass !== null) this._onHassUpdate();
  }

  disconnectedCallback(): void {
    this._unsubscribeCapture();
    this._connection = null;
    this._editor.close();
    this._copy.close();
  }

  private _upgradeProperty(name: "hass" | "panel"): void {
    const self = this as unknown as Record<string, unknown>;
    if (!Object.prototype.hasOwnProperty.call(this, name)) return;
    const value = self[name];
    delete self[name];
    self[name] = value;
  }

  /**
   * Called on every `set hass`. Only a new WS connection (subscribe + load)
   * or a language / admin change (re-render) does any work.
   */
  private _onHassUpdate(): void {
    const hass = this._hass;
    if (hass === null) return;
    const lang = pickLang(hass.language);
    const canWrite = hass.user?.is_admin === true;
    const metaChanged = lang !== this._lang || canWrite !== this._canWrite;
    this._lang = lang;
    this._t = makeT(lang);
    this._canWrite = canWrite;

    if (hass.connection !== this._connection) {
      this._connection = hass.connection;
      this._capture.reset();
      this._subscribeCapture();
      void this._load();
    } else if (metaChanged) {
      this._renderAll();
    }
  }

  /* ---- data ---- */

  private _createContext(): PanelContext {
    const panel = this;
    return {
      get hass() {
        return panel._hass;
      },
      get t() {
        return panel._t;
      },
      get lang() {
        return panel._lang;
      },
      get canWrite() {
        return panel._canWrite;
      },
      get snapshot() {
        return panel._snapshot;
      },
      api() {
        if (panel._hass === null) throw new Error("hass is not set");
        return new ButtonHubApi(panel._hass);
      },
      refresh: () => panel._load(),
      findEntity: (entityId) => panel._findEntity(entityId),
      openCopy: (rule) => panel._copy.open(rule),
    };
  }

  private async _load(): Promise<void> {
    const hass = this._hass;
    if (hass === null) return;
    const token = ++this._loadToken;
    this._loading = true;
    this._error = null;
    this._renderHeader();
    this._renderContent();
    try {
      const snapshot = await new ButtonHubApi(hass).fetchSnapshot();
      if (token === this._loadToken) this._snapshot = snapshot;
    } catch (error) {
      if (token === this._loadToken) this._error = errorMessage(error);
    }
    if (token !== this._loadToken) return;
    this._loading = false;
    this._renderAll();
  }

  private _subscribeCapture(): void {
    this._unsubscribeCapture();
    const hass = this._hass;
    if (hass === null) return;
    const token = ++this._subToken;
    this._captureError = null;
    new ButtonHubApi(hass)
      .subscribeCapture((message) => {
        if (token !== this._subToken) return;
        this._capture.handle(message);
      })
      .then((unsubscribe) => {
        if (token !== this._subToken) {
          void Promise.resolve(unsubscribe()).catch(() => undefined);
          return;
        }
        this._unsubscribe = unsubscribe;
      })
      .catch((error: unknown) => {
        if (token !== this._subToken) return;
        this._captureError = errorMessage(error);
        this._renderCapture();
      });
  }

  private _unsubscribeCapture(): void {
    this._subToken++;
    const unsubscribe = this._unsubscribe;
    this._unsubscribe = null;
    if (unsubscribe === null) return;
    try {
      void Promise.resolve(unsubscribe()).catch(() => undefined);
    } catch {
      /* the connection is gone already */
    }
  }

  private _onCapture(event: CapturedEvent | undefined): void {
    this._renderCapture();
    if (event === undefined) return;
    flashMatrix(this._contentEl, event.entity_id, event.gesture, event.ignored || event.suppressed);
  }

  private _findEntity(entityId: string): SwitchEntity | null {
    const snapshot = this._snapshot;
    if (snapshot === null) return null;
    for (const device of snapshot.switches) {
      for (const entity of device.entities) {
        if (entity.entity_id === entityId) return entity;
      }
    }
    return null;
  }

  private _openEditor(entityId: string, gesture: string): void {
    const entity = this._findEntity(entityId);
    if (entity !== null) this._editor.open(entity, gesture);
  }

  private async _deleteRule(ruleId: string): Promise<void> {
    const hass = this._hass;
    if (hass === null) return;
    try {
      await new ButtonHubApi(hass).deleteRule(ruleId);
      await this._load();
    } catch (error) {
      this._error = this._t("deleteError", { error: errorMessage(error) });
      this._renderHeader();
    }
  }

  /* ---- rendering ---- */

  private _renderAll(): void {
    this._renderHeader();
    this._renderCapture();
    this._renderContent();
    this._renderProblems();
  }

  private _renderHeader(): void {
    const t = this._t;
    const snapshot = this._snapshot;
    const refresh = el("button", {
      attrs: { type: "button" },
      text: this._loading && snapshot !== null ? t("refreshing") : t("refresh"),
      on: {
        click: () => {
          void this._load();
        },
      },
    });
    refresh.disabled = this._loading || this._hass === null;

    const nodes: Child[] = [
      el("div", { class: "title-row" }, el("h1", { text: t("title") }), refresh),
    ];
    if (snapshot !== null) {
      const buttons = snapshot.switches.reduce((sum, device) => sum + device.entities.length, 0);
      const problems = snapshot.orphans.length + snapshot.conflicts.length;
      const stat = (label: string, count: number, problem: boolean): HTMLElement =>
        el(
          "span",
          { class: problem ? "stat problem" : "stat" },
          `${label}: `,
          el("b", { text: String(count) }),
        );
      nodes.push(
        el(
          "div",
          { class: "stats" },
          stat(t("statRemotes"), snapshot.switches.length, false),
          " · ",
          stat(t("statButtons"), buttons, false),
          " · ",
          stat(t("statRules"), snapshot.rules.length, false),
          " · ",
          stat(t("statProblems"), problems, problems > 0),
        ),
      );
      if (snapshot.settings.observer) {
        nodes.push(
          el(
            "div",
            { class: "banner warning", attrs: { role: "status" } },
            el("span", { class: "banner-icon", attrs: { "aria-hidden": "true" } }),
            el("span", { class: "banner-text", text: t("observerBanner") }),
          ),
        );
      }
    } else if (this._error === null) {
      nodes.push(el("div", { class: "hint", text: t("loading") }));
    }
    if (this._error !== null) {
      nodes.push(
        el(
          "div",
          { class: "banner error", attrs: { role: "alert" } },
          el("span", { class: "banner-icon", attrs: { "aria-hidden": "true" } }),
          el("span", { class: "banner-text", text: t("loadError", { error: this._error }) }),
          el("button", {
            attrs: { type: "button" },
            text: t("retry"),
            on: {
              click: () => {
                void this._load();
              },
            },
          }),
        ),
      );
    }
    fill(this._headerEl, ...nodes);
  }

  private _renderCapture(): void {
    const snapshot = this._snapshot;
    renderCapture(this._captureEl, this._capture.events, {
      t: this._t,
      lang: this._lang,
      enabled: this._capture.enabled ?? snapshot?.capture_enabled ?? true,
      error: this._captureError,
      open: this._logOpen,
      onToggle: (open) => {
        this._logOpen = open;
      },
      entityName: (entityId) => this._findEntity(entityId)?.name || entityId,
    });
  }

  private _renderContent(): void {
    const t = this._t;
    const snapshot = this._snapshot;
    const nodes: Child[] = [el("h2", { class: "section-title", text: t("matrixTitle") })];
    const buttons = snapshot?.switches.reduce((sum, device) => sum + device.entities.length, 0) ?? 0;
    if (snapshot === null) {
      if (this._error === null) nodes.push(el("p", { class: "hint", text: t("loading") }));
    } else if (buttons === 0) {
      nodes.push(
        el(
          "div",
          { class: "empty" },
          el("h3", { text: t("emptyTitle") }),
          el("p", { text: t("emptyText") }),
          el("p", { text: t("emptyHint") }),
        ),
      );
    } else {
      nodes.push(el("p", { class: "hint", text: t("matrixHint") }));
      const wrap = el("div", { class: "matrix-wrap" });
      renderMatrix(wrap, snapshot, { t, lang: this._lang, canWrite: this._canWrite });
      nodes.push(wrap);
    }
    fill(this._contentEl, ...nodes);
  }

  /** Delete button with a second click as confirmation. */
  private _deleteButton(ruleId: string): HTMLButtonElement {
    const t = this._t;
    const button = el("button", { class: "small danger", attrs: { type: "button" }, text: t("delete") });
    let armed = false;
    let timer = 0;
    button.addEventListener("click", () => {
      if (!armed) {
        armed = true;
        button.textContent = t("confirm");
        timer = window.setTimeout(() => {
          armed = false;
          button.textContent = t("delete");
        }, CONFIRM_MS);
        return;
      }
      window.clearTimeout(timer);
      button.disabled = true;
      void this._deleteRule(ruleId).then(() => {
        if (button.isConnected) button.disabled = false;
      });
    });
    return button;
  }

  private _renderProblems(): void {
    const snapshot = this._snapshot;
    const t = this._t;
    const lang = this._lang;
    const problems = snapshot === null ? 0 : snapshot.orphans.length + snapshot.conflicts.length;
    this._problemsEl.hidden = problems === 0;
    if (snapshot === null || problems === 0) {
      this._problemsEl.replaceChildren();
      return;
    }
    const nodes: Child[] = [el("h2", { class: "section-title", text: t("problemsTitle") })];

    if (snapshot.orphans.length > 0) {
      const list = el("ul", { class: "problem-list" });
      for (const rule of snapshot.orphans) {
        const item = el(
          "li",
          { class: "problem-item" },
          el(
            "div",
            { class: "problem-text" },
            el("div", { text: rule.label || ruleDisplayName(rule, lang) }),
            el("div", {
              class: "problem-sub",
              text: `${rule.entity_id} · ${gestureLabel(rule.gesture, lang)}`,
            }),
          ),
        );
        if (this._canWrite) item.append(this._deleteButton(rule.id));
        list.append(item);
      }
      nodes.push(
        el(
          "div",
          { class: "problem-group" },
          el("h3", { text: t("orphansTitle") }),
          el("p", { class: "hint", text: t("orphansHint") }),
          list,
        ),
      );
    }

    if (snapshot.conflicts.length > 0) {
      const list = el("ul", { class: "problem-list" });
      for (const conflict of snapshot.conflicts) {
        const entity = this._findEntity(conflict.entity_id);
        const rules = el("ul", { class: "problem-rules" });
        for (const ruleId of conflict.rule_ids) {
          const rule = snapshot.rules.find((candidate) => candidate.id === ruleId);
          const row = el(
            "li",
            {},
            el("span", { class: "problem-text", text: rule ? rule.label || ruleDisplayName(rule, lang) : ruleId }),
          );
          if (this._canWrite) row.append(this._deleteButton(ruleId));
          rules.append(row);
        }
        list.append(
          el(
            "li",
            { class: "problem-item" },
            el(
              "div",
              { class: "problem-text" },
              el("div", {
                text: t("conflictItem", {
                  entity: entity === null ? conflict.entity_id : entity.name || conflict.entity_id,
                  gesture: gestureLabel(conflict.gesture, lang),
                  count: conflict.press_count === null ? "" : ` ×${conflict.press_count}`,
                }),
              }),
              el("div", { class: "problem-sub", text: conflict.entity_id }),
              rules,
            ),
          ),
        );
      }
      nodes.push(
        el(
          "div",
          { class: "problem-group" },
          el("h3", { text: t("conflictsTitle") }),
          el("p", { class: "hint", text: t("conflictsHint") }),
          list,
        ),
      );
    }
    fill(this._problemsEl, ...nodes);
  }

  /* ---- dialogs: Escape closes the top one, Tab stays inside it ---- */

  private _onOverlayKeydown(event: KeyboardEvent): void {
    const top = this._copy.isOpen ? this._copy.element : this._editor.element;
    if (top === null) return;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      if (this._copy.isOpen) this._copy.close();
      else this._editor.close();
      return;
    }
    if (event.key !== "Tab") return;
    const focusables = focusableElements(top);
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (first === undefined || last === undefined) return;
    const active = (top.getRootNode() as ShadowRoot).activeElement;
    const inside = active !== null && top.contains(active);
    if (event.shiftKey && (active === first || !inside)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (active === last || !inside)) {
      event.preventDefault();
      first.focus();
    }
  }
}

/** Registers `<button-hub-panel>`; a no-op outside a browser. */
export function defineButtonHubPanel(): void {
  if (typeof customElements === "undefined" || typeof HTMLElement === "undefined") return;
  if (customElements.get(PANEL_TAG) !== undefined) return;
  customElements.define(PANEL_TAG, ButtonHubPanel);
}

defineButtonHubPanel();
