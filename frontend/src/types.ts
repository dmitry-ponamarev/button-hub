/**
 * Types of the `button_hub` WebSocket contract and of the parts of the Home
 * Assistant frontend object the panel uses.
 */

import type { ButtonHubApi } from "./api";
import type { Lang, TFunction } from "./strings";

export type ScriptAction = Record<string, unknown>;
export type ScriptCondition = Record<string, unknown>;

export type RuleMode = "single" | "restart" | "queued" | "parallel";

export interface Rule {
  id: string;
  device_id: string | null;
  entity_id: string;
  /** Omitted by the backend when the entity has no unique id. */
  entity_unique_id?: string | null;
  /** "single" | "double" | "triple" | "long" | "release" | "raw:<event_type>" */
  gesture: string;
  /** null = any */
  press_count: number | null;
  actions: ScriptAction[];
  conditions: ScriptCondition[];
  mode: RuleMode;
  /** "SILENT" | "DEBUG" | "INFO" | "WARNING" | "ERROR" | ... */
  max_exceeded: string;
  enabled: boolean;
  name: string;
  /** Human label computed by the backend (name or "entity_id · gesture"). */
  label: string;
}

export interface GestureOption {
  gesture: string;
  press_count: number | null;
  event_types: string[];
}

export interface SwitchEntity {
  entity_id: string;
  /** Friendly name. */
  name: string;
  /** Button label without the device name, lower-cased. */
  label: string;
  device_class: string | null;
  available: boolean;
  event_types: string[];
  gestures: GestureOption[];
  rule_count: number;
  has_conflict: boolean;
  is_button: boolean;
}

export interface SwitchDevice {
  device_id: string | null;
  name: string;
  manufacturer: string | null;
  model: string | null;
  has_yaml_automation: boolean;
  entities: SwitchEntity[];
}

export interface Conflict {
  entity_id: string;
  gesture: string;
  press_count: number | null;
  rule_ids: string[];
}

export interface HubSettings {
  debounce_ms: number;
  resolution_ms: number;
  observer: boolean;
}

export interface Snapshot {
  rules: Rule[];
  switches: SwitchDevice[];
  orphans: Rule[];
  conflicts: Conflict[];
  settings: HubSettings;
  capture_enabled: boolean;
}

export interface CapturedEvent {
  kind: "event";
  time: string;
  entity_id: string;
  event_type: string;
  press_count: number | null;
  /** null when the raw event type is deliberately ignored. */
  gesture: string | null;
  matched: string[];
  executed: string[];
  suppressed: boolean;
  ignored: boolean;
  observer: boolean;
}

export interface CaptureState {
  kind: "state";
  enabled: boolean;
}

export type CaptureMessage = CapturedEvent | CaptureState;

/** First payload of the `button_hub/capture` subscription. */
export interface CaptureInit {
  enabled: boolean;
  events: CapturedEvent[];
}

export type CapturePayload = CaptureInit | CaptureMessage;

export interface SimulateMatch {
  rule_id: string;
  name: string;
  enabled: boolean;
  conditions_passed: boolean | null;
  actions: ScriptAction[];
  /** True when several rules match the simulated gesture. */
  conflict?: boolean;
}

export interface SimulateResult {
  entity_id: string;
  event_type: string;
  press_count: number | null;
  gesture: string | null;
  ignored: boolean;
  matches: SimulateMatch[];
}

export interface SaveResult {
  rule: Rule;
}

export interface DeleteResult {
  deleted: boolean;
}

export interface CopySkip {
  rule_id: string;
  entity_id: string;
  reason: string;
}

export interface CopyResult {
  /** Fresh rules; the backend sends them without the computed `label`. */
  created: Array<Omit<Rule, "label">>;
  skipped: CopySkip[];
}

/* ---- Home Assistant objects (only what the panel touches) ---- */

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassService {
  name?: string;
  description?: string;
  fields?: Record<string, unknown>;
  target?: unknown;
}

export interface HassUser {
  id?: string;
  name?: string;
  is_admin?: boolean;
  language?: string;
}

export type Unsubscribe = () => void | Promise<void>;

export interface HassConnection {
  subscribeMessage<T>(
    callback: (message: T) => void,
    subscription: Record<string, unknown>,
  ): Promise<Unsubscribe>;
}

export interface HomeAssistant {
  /** Resolves with `result`; rejects with an Error carrying the server error text. */
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  connection: HassConnection;
  states: Record<string, HassEntity>;
  services: Record<string, Record<string, HassService>>;
  user?: HassUser | null;
  language?: string;
  localize?: (key: string, ...args: unknown[]) => string;
}

export interface PanelInfo {
  config?: Record<string, unknown>;
  [key: string]: unknown;
}

/** What the dialogs may ask from the panel. Everything is read lazily. */
export interface PanelContext {
  readonly hass: HomeAssistant | null;
  readonly t: TFunction;
  readonly lang: Lang;
  readonly canWrite: boolean;
  readonly snapshot: Snapshot | null;
  api(): ButtonHubApi;
  refresh(): Promise<void>;
  findEntity(entityId: string): SwitchEntity | null;
  openCopy(rule: Rule): void;
}
