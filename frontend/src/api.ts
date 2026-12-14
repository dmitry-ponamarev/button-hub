/**
 * WebSocket calls of the `button_hub` contract.
 *
 * `hass.callWS` adds the request id itself and resolves with `result`; it
 * rejects with an Error whose `message` is the server error text.
 */

import type {
  CapturePayload,
  CopyResult,
  DeleteResult,
  SaveResult,
  SimulateResult,
  Snapshot,
  Rule,
  HomeAssistant,
  Unsubscribe,
} from "./types";

let nextId = 1;

export class ButtonHubApi {
  private readonly hass: HomeAssistant;

  constructor(hass: HomeAssistant) {
    this.hass = hass;
  }

  private call<T>(type: string, params: Record<string, unknown> = {}): Promise<T> {
    return this.hass.callWS<T>({ id: nextId++, type, ...params });
  }

  /** `button_hub/rules` — available to every user. */
  fetchSnapshot(): Promise<Snapshot> {
    return this.call<Snapshot>("button_hub/rules");
  }

  /** `button_hub/capture` — available to every user. */
  subscribeCapture(callback: (message: CapturePayload) => void): Promise<Unsubscribe> {
    return this.hass.connection.subscribeMessage<CapturePayload>(callback, {
      type: "button_hub/capture",
    });
  }

  /** `button_hub/simulate` — admin only. */
  simulate(entityId: string, eventType: string, pressCount: number | null): Promise<SimulateResult> {
    const params: Record<string, unknown> = { entity_id: entityId, event_type: eventType };
    if (pressCount !== null) params.press_count = pressCount;
    return this.call<SimulateResult>("button_hub/simulate", params);
  }

  /** `button_hub/rule/save` — admin only. `id` present = update, absent = create. */
  saveRule(rule: Partial<Rule>): Promise<SaveResult> {
    return this.call<SaveResult>("button_hub/rule/save", { rule });
  }

  /** `button_hub/rule/delete` — admin only. */
  deleteRule(ruleId: string): Promise<DeleteResult> {
    return this.call<DeleteResult>("button_hub/rule/delete", { rule_id: ruleId });
  }

  /** `button_hub/rule/copy` — admin only. */
  copyRules(ruleIds: string[], entityIds: string[]): Promise<CopyResult> {
    return this.call<CopyResult>("button_hub/rule/copy", {
      rule_ids: ruleIds,
      entity_ids: entityIds,
    });
  }
}
