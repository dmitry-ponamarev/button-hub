/**
 * Copy dialog: copies one saved rule to the same button of other remotes.
 *
 * Candidates are the entities that sit on another device, carry the same
 * button `label` as the source and support the gesture. The backend has the
 * final say: whatever it refuses lands in `skipped` with a reason.
 */

import { activeElementOf, el, errorMessage, fill, type Child } from "./dom";
import { ruleDisplayName, rulesFor, supportsGesture } from "./matrix";
import { gestureLabel, reasonText } from "./strings";
import type { CopyResult, PanelContext, Rule, Snapshot, SwitchEntity } from "./types";

export interface CopyTarget {
  entity: SwitchEntity;
  deviceName: string;
  hasRule: boolean;
}

interface Located {
  entity: SwitchEntity;
  deviceName: string;
  deviceId: string | null;
}

function locate(snapshot: Snapshot, entityId: string): Located | null {
  for (const device of snapshot.switches) {
    for (const entity of device.entities) {
      if (entity.entity_id === entityId) {
        return { entity, deviceName: device.name, deviceId: device.device_id };
      }
    }
  }
  return null;
}

/**
 * Entities on a different device with the same label that support `gesture`.
 * Device-less entities all share the "no device" id, so they are never targets
 * of each other (the backend skips them with `label_mismatch`). An empty
 * source label matches nothing.
 */
export function findCopyTargets(
  snapshot: Snapshot,
  sourceEntityId: string,
  gesture: string,
): CopyTarget[] {
  const source = locate(snapshot, sourceEntityId);
  if (source === null || source.entity.label === "") return [];
  const targets: CopyTarget[] = [];
  for (const device of snapshot.switches) {
    if (device.device_id === source.deviceId) continue;
    for (const entity of device.entities) {
      if (entity.entity_id === sourceEntityId) continue;
      if (entity.label !== source.entity.label) continue;
      if (!supportsGesture(entity, gesture)) continue;
      targets.push({
        entity,
        deviceName: device.name,
        hasRule: rulesFor(snapshot.rules, entity.entity_id, gesture).length > 0,
      });
    }
  }
  return targets;
}

export class CopyDialog {
  private overlay: HTMLElement | null = null;
  private returnFocus: HTMLElement | null = null;
  private busy = false;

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

  open(rule: Rule): void {
    const snapshot = this.ctx.snapshot;
    if (snapshot === null || !this.ctx.canWrite) return;
    const { t, lang } = this.ctx;
    const source = locate(snapshot, rule.entity_id);
    const targets = findCopyTargets(snapshot, rule.entity_id, rule.gesture);
    const ruleName = ruleDisplayName(rule, lang);
    const gesture = gestureLabel(rule.gesture, lang);

    const inputs: HTMLInputElement[] = [];
    const list = el("div", { class: "copy-list" });
    for (const target of targets) {
      const input = el("input", {
        attrs: { type: "checkbox", value: target.entity.entity_id },
        props: { checked: true },
      });
      inputs.push(input);
      const name = target.entity.name || target.entity.entity_id;
      const sub =
        target.entity.entity_id + (target.hasRule ? ` · ${t("copyHasRule")}` : "");
      list.append(
        el(
          "label",
          { class: "checkbox copy-item" },
          input,
          el(
            "span",
            { class: "copy-text" },
            el("span", { text: target.deviceName ? `${target.deviceName} — ${name}` : name }),
            el("span", { class: "hint", text: sub }),
          ),
        ),
      );
    }

    const result = el("div", { class: "copy-result", attrs: { role: "status", hidden: true } });
    const error = el("div", { class: "form-error", attrs: { role: "alert", hidden: true } });

    const closeButton = el("button", {
      attrs: { type: "button" },
      text: t("cancel"),
      on: { click: () => this.close() },
    });
    const copyButton = el("button", {
      class: "primary",
      attrs: { type: "button" },
      text: t("copyAction"),
      on: {
        click: () => {
          const entityIds = inputs.filter((input) => input.checked).map((input) => input.value);
          if (entityIds.length === 0) return;
          void this._copy(rule, entityIds, { inputs, result, error, copyButton, closeButton });
        },
      },
    });
    copyButton.disabled = targets.length === 0;

    let emptyNote: string;
    if (source === null || source.entity.label === "") {
      emptyNote = t("copyNoLabel");
    } else if (targets.length === 0) {
      emptyNote = t("copyNone", { label: source.entity.label, gesture });
    } else {
      emptyNote = t("copyHint");
    }

    const body = el(
      "div",
      { class: "dialog-body" },
      el("div", {
        text: t("copySource", {
          rule: ruleName,
          entity: source === null ? rule.entity_id : source.entity.name || source.entity.entity_id,
          gesture,
        }),
      }),
      el("div", { class: "hint", text: emptyNote }),
      targets.length > 0 ? list : null,
      result,
      error,
    );
    const dialog = el(
      "div",
      {
        class: "dialog",
        attrs: { role: "dialog", "aria-modal": "true", "aria-labelledby": "bh-copy-title" },
      },
      el(
        "div",
        { class: "dialog-header" },
        el("h2", { attrs: { id: "bh-copy-title" }, text: t("copyTitle") }),
        el("button", {
          class: "icon",
          attrs: { type: "button", "aria-label": t("close"), title: t("close") },
          text: "✕",
          on: { click: () => this.close() },
        }),
      ),
      body,
      el("div", { class: "dialog-footer" }, el("span", { class: "spacer" }), closeButton, copyButton),
    );

    const wasOpen = this.overlay !== null;
    this._removeOverlay();
    if (!wasOpen) this.returnFocus = activeElementOf(this.host);
    const overlay = el("div", { class: "overlay second" }, dialog);
    this.host.append(overlay);
    this.overlay = overlay;
    (inputs[0] ?? copyButton).focus();
  }

  close(): void {
    if (this.busy) return;
    this._removeOverlay();
    const target = this.returnFocus;
    this.returnFocus = null;
    if (target !== null && target.isConnected) target.focus();
  }

  private _removeOverlay(): void {
    this.overlay?.remove();
    this.overlay = null;
  }

  private async _copy(
    rule: Rule,
    entityIds: string[],
    ui: {
      inputs: HTMLInputElement[];
      result: HTMLElement;
      error: HTMLElement;
      copyButton: HTMLButtonElement;
      closeButton: HTMLButtonElement;
    },
  ): Promise<void> {
    const { t } = this.ctx;
    this.busy = true;
    ui.copyButton.disabled = true;
    ui.copyButton.textContent = t("copying");
    ui.closeButton.disabled = true;
    ui.error.hidden = true;
    try {
      const response: CopyResult = await this.ctx.api().copyRules([rule.id], entityIds);
      const nodes: Child[] = [el("div", { text: t("copyCreated", { n: response.created.length }) })];
      if (response.skipped.length > 0) {
        nodes.push(el("div", { text: t("copySkipped", { n: response.skipped.length }) }));
        const list = el("ul");
        for (const skip of response.skipped) {
          const entity = this.ctx.findEntity(skip.entity_id);
          const name = entity === null ? skip.entity_id : entity.name || skip.entity_id;
          list.append(el("li", { text: `${name} — ${reasonText(skip.reason, t)}` }));
        }
        nodes.push(list);
      }
      fill(ui.result, ...nodes);
      ui.result.hidden = false;
      for (const input of ui.inputs) input.disabled = true;
      ui.copyButton.hidden = true;
      ui.closeButton.textContent = t("close");
      await this.ctx.refresh();
    } catch (error) {
      ui.error.textContent = t("copyError", { error: errorMessage(error) });
      ui.error.hidden = false;
      ui.copyButton.disabled = false;
      ui.copyButton.textContent = t("copyAction");
    } finally {
      this.busy = false;
      if (ui.closeButton.isConnected) ui.closeButton.disabled = false;
    }
  }
}
