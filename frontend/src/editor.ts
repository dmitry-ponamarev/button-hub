/**
 * Rule editor: an overlay with a plain HTML form.
 *
 * A cell click opens this dialog for one (entity, gesture):
 *   - no rule      -> the form for a new rule;
 *   - one rule     -> the form for that rule;
 *   - several rules -> a list to pick from (or to create one more).
 *
 * The action builder handles exactly one service call. Anything richer
 * (`if` / `choose` / `sequence` / several steps) is shown as raw JSON instead,
 * and that advanced mode can be switched on for any rule.
 */

import {
  activeElementOf,
  el,
  errorMessage,
  fill,
  focusableElements,
  isRecord,
  type Child,
} from "./dom";
import {
  buildServiceCall,
  describeActions,
  isRawGesture,
  parsePlainServiceCall,
  RAW_PREFIX,
  ruleDisplayName,
  rulesFor,
} from "./matrix";
import { gestureLabel } from "./strings";
import type {
  HassService,
  HomeAssistant,
  PanelContext,
  Rule,
  RuleMode,
  ScriptAction,
  ScriptCondition,
  SwitchEntity,
} from "./types";

const MODES: readonly RuleMode[] = ["single", "restart", "queued", "parallel"];
const MAX_LEVELS: readonly string[] = ["SILENT", "DEBUG", "INFO", "WARNING", "ERROR"];

interface OptionItem {
  value: string;
  label: string;
  title: string;
  search: string;
}

interface GestureChoice {
  gesture: string;
  /** press_count hints of the entity options carrying this gesture name. */
  hints: number[];
}

interface EditorState {
  entity: SwitchEntity;
  gesture: string;
  rules: Rule[];
  /** The rule being edited; null while creating a new one. */
  rule: Rule | null;
  view: "pick" | "form";
}

interface FormRefs {
  name: HTMLInputElement;
  gesture: HTMLSelectElement;
  pressCount: HTMLInputElement;
  pressCountError: HTMLElement;
  mode: HTMLSelectElement;
  maxExceeded: HTMLSelectElement;
  enabled: HTMLInputElement;
  advanced: HTMLInputElement;
  builder: HTMLElement;
  advancedBox: HTMLElement;
  serviceFilter: HTMLInputElement;
  service: HTMLSelectElement;
  serviceError: HTMLElement;
  targetFilter: HTMLInputElement;
  target: HTMLSelectElement;
  targetHint: HTMLElement;
  data: HTMLTextAreaElement;
  dataError: HTMLElement;
  actionsJson: HTMLTextAreaElement;
  actionsError: HTMLElement;
  conditions: HTMLTextAreaElement;
  conditionsError: HTMLElement;
  formError: HTMLElement;
  simResult: HTMLElement;
  confirmBar: HTMLElement;
  saveButton: HTMLButtonElement;
  cancelButton: HTMLButtonElement;
  deleteButton: HTMLButtonElement | null;
  copyButton: HTMLButtonElement | null;
  simulateButton: HTMLButtonElement | null;
}

/* ---- small helpers ---- */

function field(id: string, labelText: string, control: HTMLElement, ...extra: Child[]): HTMLElement {
  return el(
    "div",
    { class: "field" },
    el("label", { attrs: { for: id }, text: labelText }),
    control,
    ...extra,
  );
}

function errorBox(): HTMLElement {
  return el("div", { class: "field-error", attrs: { role: "alert", hidden: true } });
}

function setFieldError(control: HTMLElement, box: HTMLElement, message: string | null): void {
  if (message === null) {
    box.textContent = "";
    box.hidden = true;
    control.removeAttribute("aria-invalid");
    return;
  }
  box.textContent = message;
  box.hidden = false;
  control.setAttribute("aria-invalid", "true");
}

function selectOptions(
  select: HTMLSelectElement,
  values: readonly string[],
  label: (value: string) => string,
  current: string,
): void {
  const all = values.includes(current) ? values : [...values, current];
  select.replaceChildren(...all.map((value) => new Option(label(value), value, false, value === current)));
  select.value = current;
}

function parseJson(text: string): { value: unknown; error: string | null } {
  try {
    return { value: JSON.parse(text), error: null };
  } catch (error) {
    return { value: undefined, error: errorMessage(error) };
  }
}

function isObjectArray(value: unknown): value is Record<string, unknown>[] {
  return Array.isArray(value) && value.every(isRecord);
}

function domainOf(action: string): string | null {
  const domain = action.split(".")[0];
  return action === "" || domain === undefined || domain === "" ? null : domain;
}

/** Raw event type to simulate `gesture` with, or null when unknown. */
export function eventTypeFor(entity: SwitchEntity, gesture: string): string | null {
  for (const option of entity.gestures) {
    if (option.gesture === gesture && option.event_types.length > 0) {
      return option.event_types[0] ?? null;
    }
  }
  const raw = gesture.slice(RAW_PREFIX.length);
  return isRawGesture(gesture) && raw !== "" ? raw : null;
}

function gestureChoices(entity: SwitchEntity, extra: readonly string[]): GestureChoice[] {
  const choices: GestureChoice[] = [];
  const seen = new Map<string, GestureChoice>();
  const add = (gesture: string): GestureChoice => {
    let choice = seen.get(gesture);
    if (choice === undefined) {
      choice = { gesture, hints: [] };
      seen.set(gesture, choice);
      choices.push(choice);
    }
    return choice;
  };
  for (const option of entity.gestures) {
    const choice = add(option.gesture);
    if (option.press_count !== null && !choice.hints.includes(option.press_count)) {
      choice.hints.push(option.press_count);
    }
  }
  for (const gesture of extra) add(gesture);
  for (const choice of choices) choice.hints.sort((a, b) => a - b);
  return choices;
}

function serviceDisplayName(
  hass: HomeAssistant,
  domain: string,
  service: string,
  definition: HassService,
): string {
  const key = `component.${domain}.services.${service}.name`;
  if (typeof hass.localize === "function") {
    const localized = hass.localize(key);
    if (localized && localized !== key) return localized;
  }
  return definition.name ?? definition.description ?? "";
}

function collectServices(hass: HomeAssistant | null): OptionItem[] {
  if (hass === null) return [];
  const items: OptionItem[] = [];
  const services = hass.services ?? {};
  for (const domain of Object.keys(services).sort()) {
    const group = services[domain];
    if (!group) continue;
    for (const service of Object.keys(group).sort()) {
      const definition: HassService = group[service] ?? {};
      const value = `${domain}.${service}`;
      const extra = serviceDisplayName(hass, domain, service, definition);
      items.push({
        value,
        label: extra ? `${value} — ${extra}` : value,
        title: definition.description ?? "",
        search: `${value} ${extra}`.toLowerCase(),
      });
    }
  }
  return items;
}

function collectEntities(
  hass: HomeAssistant | null,
  domain: string | null,
  lang: string,
): OptionItem[] {
  if (hass === null || domain === null) return [];
  const items: OptionItem[] = [];
  for (const [entityId, state] of Object.entries(hass.states ?? {})) {
    if (entityId.split(".")[0] !== domain) continue;
    const friendly = state?.attributes?.friendly_name;
    const name = typeof friendly === "string" ? friendly : "";
    items.push({
      value: entityId,
      label: name ? `${name} — ${entityId}` : entityId,
      title: "",
      search: `${name} ${entityId}`.toLowerCase(),
    });
  }
  items.sort((a, b) => a.label.localeCompare(b.label, lang));
  return items;
}

/**
 * Refills a select with the items matching `filter`. Values of `keep` stay in
 * the list (and selected) even when the filter hides them.
 */
function fillOptions(
  select: HTMLSelectElement,
  items: readonly OptionItem[],
  filter: string,
  keep: ReadonlySet<string>,
  placeholder: string,
): void {
  const query = filter.trim().toLowerCase();
  const matching = query === "" ? items : items.filter((item) => item.search.includes(query));
  const fragment = document.createDocumentFragment();
  if (!select.multiple) fragment.append(new Option(placeholder, ""));
  const shown = new Set<string>();
  for (const item of matching) {
    const option = new Option(item.label, item.value);
    if (item.title) option.title = item.title;
    if (keep.has(item.value)) option.selected = true;
    shown.add(item.value);
    fragment.append(option);
  }
  for (const value of keep) {
    if (value === "" || shown.has(value)) continue;
    const item = items.find((candidate) => candidate.value === value);
    const option = new Option(item?.label ?? value, value, false, true);
    fragment.append(option);
  }
  select.replaceChildren(fragment);
}

function preventEnterSubmit(event: KeyboardEvent): void {
  if (event.key === "Enter") event.preventDefault();
}

export class RuleEditor {
  private overlay: HTMLElement | null = null;
  private state: EditorState | null = null;
  private refs: FormRefs | null = null;
  private returnFocus: HTMLElement | null = null;
  private busy = false;
  private advanced = false;
  private services: OptionItem[] = [];
  private targets: OptionItem[] = [];
  private selectedService = "";
  private readonly selectedTargets = new Set<string>();

  constructor(
    private readonly host: HTMLElement,
    private readonly ctx: PanelContext,
  ) {}

  get isOpen(): boolean {
    return this.overlay !== null;
  }

  /** The overlay element, for the focus trap. */
  get element(): HTMLElement | null {
    return this.overlay;
  }

  /** Opens the editor for one cell of the matrix. */
  open(entity: SwitchEntity, gesture: string): void {
    const rules = rulesFor(this.ctx.snapshot?.rules ?? [], entity.entity_id, gesture);
    this.state = {
      entity,
      gesture,
      rules,
      rule: rules.length === 1 ? (rules[0] ?? null) : null,
      view: rules.length > 1 ? "pick" : "form",
    };
    this._render();
  }

  close(): void {
    if (this.busy) return;
    this._removeOverlay();
    this.state = null;
    const target = this.returnFocus;
    this.returnFocus = null;
    if (target !== null && target.isConnected) target.focus();
  }

  /* ---- rendering ---- */

  private _render(): void {
    const state = this.state;
    if (state === null) return;
    if (this.overlay === null) this.returnFocus = activeElementOf(this.host);
    this._removeOverlay();
    const overlay = el("div", { class: "overlay" });
    overlay.append(state.view === "pick" ? this._buildPicker(state) : this._buildForm(state));
    this.host.append(overlay);
    this.overlay = overlay;
    this._focusFirst();
  }

  private _removeOverlay(): void {
    this.overlay?.remove();
    this.overlay = null;
    this.refs = null;
  }

  private _focusFirst(): void {
    const overlay = this.overlay;
    if (overlay === null) return;
    const preferred: HTMLInputElement | HTMLButtonElement | null =
      this.refs !== null ? this.refs.name : overlay.querySelector<HTMLButtonElement>(".picker-item");
    if (preferred !== null && !preferred.disabled) {
      preferred.focus();
      return;
    }
    focusableElements(overlay)[0]?.focus();
  }

  private _header(titleText: string): HTMLElement {
    const label = this.ctx.t("close");
    return el(
      "div",
      { class: "dialog-header" },
      el("h2", { attrs: { id: "bh-editor-title" }, text: titleText }),
      el("button", {
        class: "icon",
        attrs: { type: "button", "aria-label": label, title: label },
        text: "✕",
        on: { click: () => this.close() },
      }),
    );
  }

  private _showRule(rule: Rule | null): void {
    const state = this.state;
    if (state === null) return;
    state.rule = rule;
    state.view = "form";
    this._render();
  }

  private _buildPicker(state: EditorState): HTMLElement {
    const { t, lang, canWrite } = this.ctx;
    const list = el("div", { class: "picker-list" });
    for (const rule of state.rules) {
      const sub = describeActions(rule.actions, t, lang) + (rule.enabled ? "" : ` · ${t("ruleOff")}`);
      list.append(
        el(
          "button",
          { class: "picker-item", attrs: { type: "button" }, on: { click: () => this._showRule(rule) } },
          el("span", { class: "rule-name", text: ruleDisplayName(rule, lang) }),
          rule.press_count === null ? null : el("span", { class: "count", text: `×${rule.press_count}` }),
          el("span", { class: "picker-sub", text: sub }),
        ),
      );
    }
    const body = el(
      "div",
      { class: "dialog-body" },
      el("p", { class: "hint", text: t("pickerHint") }),
      list,
      canWrite
        ? el(
            "div",
            {},
            el("button", {
              class: "primary",
              attrs: { type: "button" },
              text: t("createNew"),
              on: { click: () => this._showRule(null) },
            }),
          )
        : null,
    );
    const footer = el(
      "div",
      { class: "dialog-footer" },
      el("span", { class: "spacer" }),
      el("button", { attrs: { type: "button" }, text: t("cancel"), on: { click: () => this.close() } }),
    );
    return el(
      "div",
      {
        class: "dialog",
        attrs: { role: "dialog", "aria-modal": "true", "aria-labelledby": "bh-editor-title" },
      },
      this._header(t("pickerTitle", { gesture: gestureLabel(state.gesture, lang) })),
      body,
      footer,
    );
  }

  private _buildForm(state: EditorState): HTMLFormElement {
    const { t, lang, canWrite, hass } = this.ctx;
    const rule = state.rule;
    const readOnly = !canWrite;

    const initialActions = rule?.actions ?? [];
    const plain = initialActions.length === 1 ? parsePlainServiceCall(initialActions[0]) : null;
    this.advanced = initialActions.length > 0 && plain === null;
    this.busy = false;
    this.services = collectServices(hass);
    this.selectedService = plain?.action ?? "";
    this.selectedTargets.clear();
    for (const id of plain?.entityIds ?? []) this.selectedTargets.add(id);
    this.targets = collectEntities(hass, domainOf(this.selectedService), lang);

    /* general */
    const name = el("input", {
      // 120 = MAX_RULE_NAME_LENGTH of the integration.
      attrs: { type: "text", id: "bh-rule-name", placeholder: t("namePlaceholder"), maxlength: "120" },
      props: { value: rule?.name ?? "" },
    });

    const gesture = el("select", { attrs: { id: "bh-rule-gesture" } });
    const choices = gestureChoices(state.entity, [state.gesture, rule?.gesture ?? state.gesture]);
    for (const choice of choices) {
      const suffix = choice.hints.length > 0 ? ` — ×${choice.hints.join(", ×")}` : "";
      gesture.append(new Option(gestureLabel(choice.gesture, lang) + suffix, choice.gesture));
    }
    gesture.value = rule?.gesture ?? state.gesture;

    const pressCount = el("input", {
      attrs: { type: "number", id: "bh-rule-press-count", min: "1", step: "1", inputmode: "numeric" },
      props: { value: rule?.press_count === null || rule?.press_count === undefined ? "" : String(rule.press_count) },
    });
    const pressCountError = errorBox();

    const mode = el("select", { attrs: { id: "bh-rule-mode" } });
    selectOptions(mode, MODES, (value) => t(`mode_${value as RuleMode}`), rule?.mode ?? "single");
    const maxExceeded = el("select", { attrs: { id: "bh-rule-max" } });
    // "SILENT" is the default of the integration for new rules.
    selectOptions(maxExceeded, MAX_LEVELS, (value) => value, rule?.max_exceeded ?? "SILENT");
    const enabled = el("input", {
      attrs: { type: "checkbox", id: "bh-rule-enabled" },
      props: { checked: rule?.enabled ?? true },
    });

    /* action builder */
    const advanced = el("input", {
      attrs: { type: "checkbox", id: "bh-rule-advanced" },
      props: { checked: this.advanced },
    });
    const serviceFilter = el("input", {
      attrs: {
        type: "search",
        id: "bh-rule-service-filter",
        placeholder: t("serviceFilter"),
        "aria-label": t("serviceFilter"),
        autocomplete: "off",
      },
      on: { keydown: preventEnterSubmit },
    });
    const service = el("select", { attrs: { id: "bh-rule-service" } });
    const serviceError = errorBox();
    const targetFilter = el("input", {
      attrs: {
        type: "search",
        id: "bh-rule-target-filter",
        placeholder: t("targetFilter"),
        "aria-label": t("targetFilter"),
        autocomplete: "off",
      },
      on: { keydown: preventEnterSubmit },
    });
    const target = el("select", { attrs: { id: "bh-rule-target", multiple: true, size: "6" } });
    const targetHint = el("div", { class: "hint" });
    const data = el("textarea", {
      attrs: { id: "bh-rule-data", rows: "3", spellcheck: "false", placeholder: "{}" },
      props: { value: plain?.data ? JSON.stringify(plain.data, null, 2) : "" },
    });
    const dataError = errorBox();
    const builder = el(
      "div",
      { class: "builder", attrs: { hidden: this.advanced } },
      el("div", { class: "field" }, serviceFilter),
      field("bh-rule-service", t("serviceLabel"), service, serviceError),
      el("div", { class: "field" }, targetFilter),
      field("bh-rule-target", t("targetLabel"), target, targetHint),
      field("bh-rule-data", t("dataLabel"), data, el("div", { class: "hint", text: t("dataHint") }), dataError),
    );

    /* advanced JSON */
    const actionsJson = el("textarea", {
      attrs: { id: "bh-rule-actions-json", rows: "10", spellcheck: "false" },
      props: { value: JSON.stringify(initialActions, null, 2) },
    });
    const actionsError = errorBox();
    const advancedBox = el(
      "div",
      { class: "advanced-box", attrs: { hidden: !this.advanced } },
      field("bh-rule-actions-json", t("actionsJsonLabel"), actionsJson, actionsError),
    );

    /* conditions */
    const conditions = el("textarea", {
      attrs: { id: "bh-rule-conditions", rows: "6", spellcheck: "false" },
      props: {
        value: rule && rule.conditions.length > 0 ? JSON.stringify(rule.conditions, null, 2) : "",
      },
    });
    const conditionsError = errorBox();
    const conditionsCount = rule && rule.conditions.length > 0 ? ` (${rule.conditions.length})` : "";
    const conditionsDetails = el(
      "details",
      { class: "advanced" },
      el("summary", { text: t("conditionsSummary") + conditionsCount }),
      field(
        "bh-rule-conditions",
        t("conditionsLabel"),
        conditions,
        el("div", { class: "hint", text: t("conditionsHint") }),
        conditionsError,
      ),
    );

    const formError = el("div", { class: "form-error", attrs: { role: "alert", hidden: true } });
    const simResult = el("div", { class: "sim-result", attrs: { role: "status", hidden: true } });

    /* footer */
    const cancelButton = el("button", {
      attrs: { type: "button" },
      text: readOnly ? t("close") : t("cancel"),
      on: { click: () => this.close() },
    });
    const saveButton = el("button", { class: "primary", attrs: { type: "submit" }, text: t("save") });
    const footer = el("div", { class: "dialog-footer" });
    let deleteButton: HTMLButtonElement | null = null;
    let copyButton: HTMLButtonElement | null = null;
    let simulateButton: HTMLButtonElement | null = null;
    let confirmBar: HTMLElement = el("div", { attrs: { hidden: true } });

    if (!readOnly) {
      simulateButton = el("button", {
        attrs: { type: "button", title: t("simulateTitle") },
        text: t("simulate"),
        on: { click: () => void this._simulate() },
      });
      footer.append(simulateButton);
      if (state.rules.length > 1) {
        const backButton = el("button", {
          attrs: { type: "button" },
          text: t("backToList"),
          on: {
            click: () => {
              state.view = "pick";
              this._render();
            },
          },
        });
        footer.append(backButton);
      }
    }
    footer.append(el("span", { class: "spacer" }));
    if (!readOnly && rule !== null) {
      deleteButton = el("button", {
        class: "danger",
        attrs: { type: "button" },
        text: t("delete"),
        on: {
          click: () => {
            if (confirmBar.hidden) {
              confirmBar.hidden = false;
              confirmBar.querySelector<HTMLElement>("button")?.focus();
            } else {
              confirmBar.hidden = true;
            }
          },
        },
      });
      copyButton = el("button", {
        attrs: { type: "button", title: t("copySavedTitle") },
        text: t("copyToOthers"),
        on: { click: () => this.ctx.openCopy(rule) },
      });
      const yes = el("button", {
        class: "danger",
        attrs: { type: "button" },
        text: t("deleteYes"),
        on: { click: () => void this._delete() },
      });
      confirmBar = el(
        "div",
        { class: "confirm-bar", attrs: { role: "alert", hidden: true } },
        el("span", { text: t("deleteConfirm", { name: ruleDisplayName(rule, lang) }) }),
        yes,
        el("button", {
          attrs: { type: "button" },
          text: t("cancel"),
          on: {
            click: () => {
              confirmBar.hidden = true;
              deleteButton?.focus();
            },
          },
        }),
      );
      footer.append(deleteButton, copyButton);
    }
    if (!readOnly) footer.append(saveButton);
    footer.append(cancelButton);

    if (readOnly) {
      for (const control of [name, pressCount, data, actionsJson, conditions]) control.readOnly = true;
      for (const control of [gesture, mode, maxExceeded, enabled, advanced, serviceFilter, targetFilter]) {
        control.disabled = true;
      }
    }

    /* wiring */
    gesture.addEventListener("change", () => {
      this._updatePressCountHint();
      this._updateSimulateState();
    });
    advanced.addEventListener("change", () => this._toggleAdvanced(advanced.checked));
    serviceFilter.addEventListener("input", () => this._fillServices());
    service.addEventListener("change", () => this._onServiceChange());
    targetFilter.addEventListener("input", () => this._fillTargets());
    target.addEventListener("change", () => this._onTargetChange());
    const pairs: Array<[HTMLElement, HTMLElement]> = [
      [pressCount, pressCountError],
      [data, dataError],
      [actionsJson, actionsError],
      [conditions, conditionsError],
    ];
    for (const [control, box] of pairs) {
      control.addEventListener("input", () => setFieldError(control, box, null));
    }

    const body = el(
      "div",
      { class: "dialog-body" },
      el("div", { class: "hint", text: `${state.entity.name || state.entity.entity_id} · ${state.entity.entity_id}` }),
      readOnly ? el("div", { class: "hint", text: t("readOnlyNote") }) : null,
      field("bh-rule-name", t("fieldName"), name),
      el(
        "div",
        { class: "grid" },
        field("bh-rule-gesture", t("fieldGesture"), gesture),
        field("bh-rule-press-count", t("fieldPressCount"), pressCount, pressCountError),
      ),
      el(
        "div",
        { class: "grid" },
        field("bh-rule-mode", t("fieldMode"), mode),
        field("bh-rule-max", t("fieldMaxExceeded"), maxExceeded),
        field("bh-rule-enabled", t("fieldEnabled"), enabled),
      ),
      el(
        "fieldset",
        {},
        el("legend", { text: t("actionsLegend") }),
        el("label", { class: "checkbox" }, advanced, el("span", { text: t("advancedMode") })),
        builder,
        advancedBox,
      ),
      conditionsDetails,
      formError,
      simResult,
      confirmBar,
    );

    const form = el(
      "form",
      {
        class: "dialog",
        attrs: {
          role: "dialog",
          "aria-modal": "true",
          "aria-labelledby": "bh-editor-title",
          novalidate: true,
        },
        on: {
          submit: (event) => {
            event.preventDefault();
            void this._save();
          },
        },
      },
      this._header(rule === null ? t("editorNew") : t("editorEdit")),
      body,
      footer,
    );

    this.refs = {
      name,
      gesture,
      pressCount,
      pressCountError,
      mode,
      maxExceeded,
      enabled,
      advanced,
      builder,
      advancedBox,
      serviceFilter,
      service,
      serviceError,
      targetFilter,
      target,
      targetHint,
      data,
      dataError,
      actionsJson,
      actionsError,
      conditions,
      conditionsError,
      formError,
      simResult,
      confirmBar,
      saveButton,
      cancelButton,
      deleteButton,
      copyButton,
      simulateButton,
    };
    this._updatePressCountHint();
    this._fillServices();
    this._fillTargets();
    this._updateSimulateState();
    return form;
  }

  /* ---- form state ---- */

  private _updatePressCountHint(): void {
    const refs = this.refs;
    const state = this.state;
    if (refs === null || state === null) return;
    const selected = refs.gesture.value;
    const hints: number[] = [];
    for (const option of state.entity.gestures) {
      if (option.gesture === selected && option.press_count !== null && !hints.includes(option.press_count)) {
        hints.push(option.press_count);
      }
    }
    hints.sort((a, b) => a - b);
    refs.pressCount.placeholder = hints.length > 0 ? String(hints[0]) : this.ctx.t("pressCountAny");
  }

  private _updateSimulateState(): void {
    const refs = this.refs;
    const state = this.state;
    if (refs === null || state === null || refs.simulateButton === null) return;
    const eventType = eventTypeFor(state.entity, refs.gesture.value);
    refs.simulateButton.disabled = this.busy || eventType === null;
    refs.simulateButton.title =
      eventType === null ? this.ctx.t("simulateNoEvent") : this.ctx.t("simulateTitle");
  }

  private _fillServices(): void {
    const refs = this.refs;
    if (refs === null) return;
    if (
      this.selectedService !== "" &&
      !this.services.some((item) => item.value === this.selectedService)
    ) {
      // The rule calls a service this Home Assistant does not know.
      this.services.push({
        value: this.selectedService,
        label: `${this.selectedService} — ${this.ctx.t("unknownService")}`,
        title: "",
        search: this.selectedService,
      });
    }
    fillOptions(
      refs.service,
      this.services,
      refs.serviceFilter.value,
      new Set([this.selectedService]),
      this.ctx.t("servicePlaceholder"),
    );
    refs.service.disabled = !this.ctx.canWrite;
  }

  private _onServiceChange(): void {
    const refs = this.refs;
    if (refs === null) return;
    const value = refs.service.value;
    if (value === this.selectedService) return;
    this.selectedService = value;
    setFieldError(refs.service, refs.serviceError, null);
    this.selectedTargets.clear();
    this.targets = collectEntities(this.ctx.hass, domainOf(value), this.ctx.lang);
    refs.targetFilter.value = "";
    this._fillTargets();
  }

  private _fillTargets(): void {
    const refs = this.refs;
    if (refs === null) return;
    const { t, canWrite } = this.ctx;
    const hasService = domainOf(this.selectedService) !== null;
    fillOptions(refs.target, this.targets, refs.targetFilter.value, this.selectedTargets, "");
    refs.target.disabled = !canWrite || !hasService;
    refs.targetFilter.disabled = !canWrite || !hasService;
    refs.targetHint.textContent = hasService
      ? `${t("targetHint")} ${t("targetSelected", { n: this.selectedTargets.size })}`
      : t("targetNone");
  }

  private _onTargetChange(): void {
    const refs = this.refs;
    if (refs === null) return;
    this.selectedTargets.clear();
    for (const option of refs.target.selectedOptions) this.selectedTargets.add(option.value);
    this._fillTargets();
  }

  private _showAdvanced(on: boolean): void {
    const refs = this.refs;
    if (refs === null) return;
    this.advanced = on;
    refs.advanced.checked = on;
    refs.builder.hidden = on;
    refs.advancedBox.hidden = !on;
  }

  private _readData(): { data: Record<string, unknown> | null } | { error: string } {
    const refs = this.refs;
    if (refs === null) return { data: null };
    const text = refs.data.value.trim();
    if (text === "") return { data: null };
    const parsed = parseJson(text);
    if (parsed.error !== null) return { error: this.ctx.t("errorJson", { error: parsed.error }) };
    if (!isRecord(parsed.value)) return { error: this.ctx.t("errorDataObject") };
    return { data: parsed.value };
  }

  private _builderActions(): ScriptAction[] {
    if (this.selectedService === "") return [];
    const read = this._readData();
    return [
      buildServiceCall({
        action: this.selectedService,
        entityIds: [...this.selectedTargets],
        data: "error" in read ? null : read.data,
      }),
    ];
  }

  /** Switches between the builder and the raw JSON textarea. */
  private _toggleAdvanced(on: boolean): void {
    const refs = this.refs;
    if (refs === null) return;
    const { t } = this.ctx;
    if (on) {
      const read = this._readData();
      if ("error" in read) {
        setFieldError(refs.data, refs.dataError, read.error);
        refs.advanced.checked = false;
        return;
      }
      refs.actionsJson.value = JSON.stringify(this._builderActions(), null, 2);
      setFieldError(refs.actionsJson, refs.actionsError, null);
      this._showAdvanced(true);
      return;
    }
    const parsed = parseJson(refs.actionsJson.value);
    if (parsed.error !== null) {
      setFieldError(refs.actionsJson, refs.actionsError, t("errorJson", { error: parsed.error }));
      refs.advanced.checked = true;
      return;
    }
    const actions = parsed.value;
    if (!Array.isArray(actions) || (actions.length > 1) || (actions.length === 1 && parsePlainServiceCall(actions[0]) === null)) {
      setFieldError(refs.actionsJson, refs.actionsError, t("errorAdvancedNotPlain"));
      refs.advanced.checked = true;
      return;
    }
    const call = actions.length === 1 ? parsePlainServiceCall(actions[0]) : null;
    this.selectedService = call?.action ?? "";
    this.selectedTargets.clear();
    for (const id of call?.entityIds ?? []) this.selectedTargets.add(id);
    this.targets = collectEntities(this.ctx.hass, domainOf(this.selectedService), this.ctx.lang);
    refs.targetFilter.value = "";
    refs.data.value = call?.data ? JSON.stringify(call.data, null, 2) : "";
    setFieldError(refs.data, refs.dataError, null);
    setFieldError(refs.service, refs.serviceError, null);
    this._fillServices();
    this._fillTargets();
    this._showAdvanced(false);
  }

  /* ---- validation and submit ---- */

  /** Shows inline errors and returns the rule to save, or null when invalid. */
  private _validate(): Partial<Rule> | null {
    const refs = this.refs;
    const state = this.state;
    if (refs === null || state === null) return null;
    const { t } = this.ctx;
    const bad: HTMLElement[] = [];
    const fail = (control: HTMLElement, box: HTMLElement, message: string): void => {
      setFieldError(control, box, message);
      bad.push(control);
    };
    refs.formError.hidden = true;

    let pressCount: number | null = null;
    const raw = refs.pressCount.value.trim();
    if (refs.pressCount.validity.badInput || (raw !== "" && (!/^\d+$/.test(raw) || Number(raw) < 1))) {
      fail(refs.pressCount, refs.pressCountError, t("errorPressCount"));
    } else if (raw !== "") {
      pressCount = Number(raw);
    }

    let actions: ScriptAction[] = [];
    if (this.advanced) {
      const parsed = parseJson(refs.actionsJson.value);
      if (parsed.error !== null) {
        fail(refs.actionsJson, refs.actionsError, t("errorJson", { error: parsed.error }));
      } else if (!isObjectArray(parsed.value)) {
        fail(refs.actionsJson, refs.actionsError, t("errorActionsArray"));
      } else {
        actions = parsed.value;
      }
    } else {
      if (this.selectedService === "") fail(refs.service, refs.serviceError, t("errorNoService"));
      const read = this._readData();
      if ("error" in read) {
        fail(refs.data, refs.dataError, read.error);
      } else {
        actions = [
          buildServiceCall({
            action: this.selectedService,
            entityIds: [...this.selectedTargets],
            data: read.data,
          }),
        ];
      }
    }

    let conditions: ScriptCondition[] = [];
    const conditionsText = refs.conditions.value.trim();
    if (conditionsText !== "") {
      const parsed = parseJson(conditionsText);
      if (parsed.error !== null) {
        fail(refs.conditions, refs.conditionsError, t("errorJson", { error: parsed.error }));
      } else if (!isObjectArray(parsed.value)) {
        fail(refs.conditions, refs.conditionsError, t("errorConditionsArray"));
      } else {
        conditions = parsed.value;
      }
    }

    if (bad.length > 0) {
      bad[0]?.focus();
      return null;
    }

    const existing = state.rule;
    const rule: Partial<Rule> = {
      entity_id: state.entity.entity_id,
      gesture: refs.gesture.value,
      press_count: pressCount,
      actions,
      conditions,
      mode: refs.mode.value as RuleMode,
      max_exceeded: refs.maxExceeded.value,
      enabled: refs.enabled.checked,
      name: refs.name.value.trim(),
    };
    if (existing !== null) rule.id = existing.id;
    // device_id / entity_unique_id are optional and recomputed by the backend;
    // they are sent only when the edited rule already carries them.
    const deviceId = existing?.device_id ?? null;
    if (deviceId !== null) rule.device_id = deviceId;
    const uniqueId = existing?.entity_unique_id ?? null;
    if (uniqueId !== null) rule.entity_unique_id = uniqueId;
    return rule;
  }

  private _setBusy(busy: boolean, kind: "saving" | "deleting" | "simulating" = "saving"): void {
    this.busy = busy;
    const refs = this.refs;
    if (refs === null) return;
    const { t } = this.ctx;
    refs.saveButton.disabled = busy;
    refs.saveButton.textContent = busy && kind === "saving" ? t("saving") : t("save");
    refs.cancelButton.disabled = busy;
    if (refs.deleteButton !== null) {
      refs.deleteButton.disabled = busy;
      refs.deleteButton.textContent = busy && kind === "deleting" ? t("deleting") : t("delete");
    }
    if (refs.copyButton !== null) refs.copyButton.disabled = busy;
    this._updateSimulateState();
  }

  private _showFormError(message: string): void {
    const refs = this.refs;
    if (refs === null) return;
    refs.formError.textContent = message;
    refs.formError.hidden = false;
  }

  private async _save(): Promise<void> {
    const rule = this._validate();
    if (rule === null) return;
    this._setBusy(true, "saving");
    try {
      await this.ctx.api().saveRule(rule);
      await this.ctx.refresh();
      this._setBusy(false);
      this.close();
    } catch (error) {
      this._showFormError(this.ctx.t("saveError", { error: errorMessage(error) }));
      this._setBusy(false);
    }
  }

  private async _delete(): Promise<void> {
    const state = this.state;
    const rule = state?.rule ?? null;
    if (state === null || rule === null) return;
    this._setBusy(true, "deleting");
    try {
      await this.ctx.api().deleteRule(rule.id);
      await this.ctx.refresh();
      this._setBusy(false);
      this.close();
    } catch (error) {
      this._showFormError(this.ctx.t("deleteError", { error: errorMessage(error) }));
      this._setBusy(false);
    }
  }

  private async _simulate(): Promise<void> {
    const refs = this.refs;
    const state = this.state;
    if (refs === null || state === null) return;
    const { t, lang } = this.ctx;
    const eventType = eventTypeFor(state.entity, refs.gesture.value);
    if (eventType === null) {
      refs.simResult.textContent = t("simulateNoEvent");
      refs.simResult.hidden = false;
      return;
    }
    const raw = refs.pressCount.value.trim();
    const pressCount = /^\d+$/.test(raw) && Number(raw) >= 1 ? Number(raw) : null;
    this._setBusy(true, "simulating");
    try {
      const result = await this.ctx.api().simulate(state.entity.entity_id, eventType, pressCount);
      const nodes: Child[] = [];
      if (result.ignored) {
        nodes.push(el("div", { text: t("simulateIgnored") }));
      } else {
        const gesture = result.gesture === null ? "—" : gestureLabel(result.gesture, lang);
        nodes.push(el("div", { text: t("simulateResult", { gesture, n: result.matches.length }) }));
      }
      if (result.matches.length > 0) {
        const list = el("ul");
        for (const match of result.matches) {
          const conditions =
            match.conditions_passed === null
              ? t("simulateCondUnknown")
              : match.conditions_passed
                ? t("simulateCondPassed")
                : t("simulateCondFailed");
          const parts = [match.name || match.rule_id];
          if (!match.enabled) parts.push(`(${t("simulateRuleOff")})`);
          if (match.conflict === true) parts.push(`(${t("conflictBadge")})`);
          parts.push(`— ${conditions}`);
          parts.push(`— ${describeActions(match.actions, t, lang)}`);
          list.append(el("li", { text: parts.join(" ") }));
        }
        nodes.push(list);
      }
      fill(refs.simResult, ...nodes);
      refs.simResult.hidden = false;
    } catch (error) {
      refs.simResult.textContent = t("simulateError", { error: errorMessage(error) });
      refs.simResult.hidden = false;
    } finally {
      this._setBusy(false);
    }
  }
}
