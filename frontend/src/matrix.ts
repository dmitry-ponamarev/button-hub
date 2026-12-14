/**
 * The gesture matrix: one row per switch entity (grouped by device), one column
 * per gesture, one cell per (entity, gesture).
 */

import { el, isRecord } from "./dom";
import { gestureLabel, rulesWord, stepsWord, type Lang, type TFunction } from "./strings";
import type { Rule, ScriptAction, Snapshot, SwitchEntity } from "./types";

export const CANONICAL_GESTURES: readonly string[] = [
  "single",
  "double",
  "triple",
  "long",
  "release",
];

export const RAW_PREFIX = "raw:";

const FLASH_MS = 1500;

export interface MatrixOptions {
  t: TFunction;
  lang: Lang;
  canWrite: boolean;
}

export interface MatrixHandlers {
  onCell(entityId: string, gesture: string): void;
}

export function isRawGesture(gesture: string): boolean {
  return gesture.startsWith(RAW_PREFIX);
}

/**
 * Canonical gestures followed by every `raw:*` gesture that occurs anywhere in
 * the snapshot (entity options or rules), sorted.
 */
export function collectColumns(snapshot: Snapshot): string[] {
  const raw = new Set<string>();
  const add = (gesture: string): void => {
    if (isRawGesture(gesture)) raw.add(gesture);
  };
  for (const device of snapshot.switches) {
    for (const entity of device.entities) {
      for (const option of entity.gestures) add(option.gesture);
    }
  }
  for (const rule of snapshot.rules) add(rule.gesture);
  return [...CANONICAL_GESTURES, ...[...raw].sort()];
}

/** An entity supports a gesture name when any of its options carries that name. */
export function supportsGesture(entity: SwitchEntity, gesture: string): boolean {
  return entity.gestures.some((option) => option.gesture === gesture);
}

export function rulesFor(rules: readonly Rule[], entityId: string, gesture: string): Rule[] {
  return rules.filter((rule) => rule.entity_id === entityId && rule.gesture === gesture);
}

export function ruleDisplayName(rule: Rule, lang: Lang): string {
  return rule.name.trim() || gestureLabel(rule.gesture, lang);
}

/* ---- service calls ---- */

export interface PlainServiceCall {
  action: string;
  entityIds: string[];
  data: Record<string, unknown> | null;
}

const SERVICE_RE = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const PLAIN_KEYS = new Set(["action", "service", "target", "data", "entity_id"]);

function toIdList(value: unknown): string[] | null {
  if (typeof value === "string") return [value];
  if (Array.isArray(value) && value.every((item) => typeof item === "string")) {
    return value as string[];
  }
  return null;
}

/**
 * Returns the parts of a single plain service call
 * (`{ action, target: { entity_id }, data }`, or the legacy `service` /
 * top-level `entity_id` spelling), or null for anything richer (`if`,
 * `choose`, `sequence`, several steps, `area_id` targets, ...).
 */
export function parsePlainServiceCall(action: unknown): PlainServiceCall | null {
  if (!isRecord(action)) return null;
  if ("action" in action && typeof action.action !== "string") return null;
  if ("service" in action && typeof action.service !== "string") return null;
  const name =
    typeof action.action === "string"
      ? action.action
      : typeof action.service === "string"
        ? action.service
        : null;
  if (name === null || !SERVICE_RE.test(name)) return null;
  if (Object.keys(action).some((key) => !PLAIN_KEYS.has(key))) return null;

  const hasTarget = "target" in action;
  const hasTopIds = "entity_id" in action;
  if (hasTarget && hasTopIds) return null;
  let entityIds: string[] = [];
  if (hasTarget) {
    const target = action.target;
    if (!isRecord(target)) return null;
    const keys = Object.keys(target);
    if (keys.length !== 1 || keys[0] !== "entity_id") return null;
    const ids = toIdList(target.entity_id);
    if (ids === null) return null;
    entityIds = ids;
  } else if (hasTopIds) {
    const ids = toIdList(action.entity_id);
    if (ids === null) return null;
    entityIds = ids;
  }

  let data: Record<string, unknown> | null = null;
  if ("data" in action) {
    if (!isRecord(action.data)) return null;
    data = action.data;
  }
  return { action: name, entityIds, data };
}

/** `{ action, target?, data? }` — `target` and `data` are omitted when empty. */
export function buildServiceCall(call: PlainServiceCall): ScriptAction {
  const action: ScriptAction = { action: call.action };
  if (call.entityIds.length > 0) action.target = { entity_id: [...call.entityIds] };
  if (call.data !== null && Object.keys(call.data).length > 0) action.data = call.data;
  return action;
}

export function describeActions(actions: readonly ScriptAction[], t: TFunction, lang: Lang): string {
  if (actions.length === 0) return t("actionsNone");
  if (actions.length === 1) {
    const call = parsePlainServiceCall(actions[0]);
    if (call !== null) {
      return call.entityIds.length > 0
        ? `${call.action} → ${call.entityIds.join(", ")}`
        : call.action;
    }
  }
  return `${actions.length} ${stepsWord(lang, actions.length)}`;
}

/* ---- rendering ---- */

interface Group {
  name: string;
  hasYaml: boolean;
  entities: SwitchEntity[];
}

function groupDevices(snapshot: Snapshot, t: TFunction): Group[] {
  const groups: Group[] = [];
  const deviceLess: SwitchEntity[] = [];
  for (const device of snapshot.switches) {
    if (device.device_id === null) {
      deviceLess.push(...device.entities);
      continue;
    }
    groups.push({
      name: device.name || t("noDevice"),
      hasYaml: device.has_yaml_automation,
      entities: device.entities,
    });
  }
  if (deviceLess.length > 0) {
    groups.push({ name: t("noDevice"), hasYaml: false, entities: deviceLess });
  }
  return groups;
}

function badge(kind: string, text: string, title?: string): HTMLElement {
  return el("span", { class: `badge ${kind}`, attrs: title ? { title } : {}, text });
}

function buildRowHead(entity: SwitchEntity, options: MatrixOptions): HTMLTableCellElement {
  const { t } = options;
  const head = el("th", {
    class: "row-head",
    attrs: { scope: "row" },
    dataset: { entity: entity.entity_id },
  });
  head.append(el("div", { class: "row-title", text: entity.name || entity.entity_id }));
  if (entity.name && entity.name !== entity.entity_id) {
    head.append(el("div", { class: "row-sub", text: entity.entity_id }));
  }
  const badges = el("div", { class: "badges" });
  if (!entity.available) badges.append(badge("muted", t("unavailable")));
  if (!entity.is_button) badges.append(badge("muted", t("notButton"), t("notButtonTitle")));
  if (entity.has_conflict) badges.append(badge("error", t("conflictBadge")));
  if (entity.gestures.length === 0) {
    badges.append(badge("muted", t("unknownGestures"), t("unknownGesturesTitle")));
  }
  head.append(badges);
  return head;
}

function distinctCounts(rules: readonly Rule[]): number[] {
  const counts = new Set<number>();
  for (const rule of rules) {
    if (rule.press_count !== null) counts.add(rule.press_count);
  }
  return [...counts].sort((a, b) => a - b);
}

function cellTitle(
  entity: SwitchEntity,
  rules: readonly Rule[],
  gesture: string,
  options: MatrixOptions,
): string {
  const { t, lang } = options;
  if (rules.length === 0) {
    return t("cellCreate", {
      entity: entity.name || entity.entity_id,
      gesture: gestureLabel(gesture, lang),
    });
  }
  return rules
    .map((rule) => {
      const count = rule.press_count === null ? "" : ` ×${rule.press_count}`;
      const state = rule.enabled ? "" : ` (${t("ruleOff")})`;
      return `${ruleDisplayName(rule, lang)}${count}${state} — ${describeActions(rule.actions, t, lang)}`;
    })
    .join("\n");
}

function buildCell(
  entity: SwitchEntity,
  gesture: string,
  rules: readonly Rule[],
  options: MatrixOptions,
): HTMLTableCellElement {
  const { lang, canWrite } = options;
  const supported = supportsGesture(entity, gesture);
  const classes = ["cell", supported ? "supported" : "unsupported"];
  if (rules.length === 0) classes.push("empty");
  else classes.push("has-rule");
  if (rules.length > 1) classes.push("conflict");
  if (rules.length > 0 && rules.every((rule) => !rule.enabled)) classes.push("off");

  const cell = el("td", {
    class: classes.join(" "),
    dataset: { entity: entity.entity_id, gesture },
  });
  if (rules.length === 0) {
    if (supported && canWrite) {
      cell.append(el("span", { class: "plus", attrs: { "aria-hidden": "true" }, text: "+" }));
    }
  } else if (rules.length === 1) {
    const rule = rules[0];
    cell.append(el("span", { class: "rule-name", text: ruleDisplayName(rule, lang) }));
    if (rule.press_count !== null) {
      cell.append(el("span", { class: "count", text: `×${rule.press_count}` }));
    }
  } else {
    cell.append(
      el("span", {
        class: "rule-count",
        text: `${rules.length} ${rulesWord(lang, rules.length)}`,
      }),
    );
    for (const count of distinctCounts(rules)) {
      cell.append(el("span", { class: "count", text: `×${count}` }));
    }
  }

  // Admins may create rules on supported cells and always manage existing ones;
  // other users can only look at existing rules.
  const interactive = rules.length > 0 || (supported && canWrite);
  if (interactive) {
    cell.tabIndex = 0;
    cell.setAttribute("role", "button");
  } else {
    cell.setAttribute("aria-disabled", "true");
  }
  if (interactive) {
    const title = cellTitle(entity, rules, gesture, options);
    cell.title = title;
    cell.setAttribute("aria-label", title);
  }
  return cell;
}

/** Fills `host` (the horizontally scrollable wrapper) with the matrix table. */
export function renderMatrix(host: HTMLElement, snapshot: Snapshot, options: MatrixOptions): void {
  const { t, lang } = options;
  const columns = collectColumns(snapshot);

  const index = new Map<string, Rule[]>();
  for (const rule of snapshot.rules) {
    const key = `${rule.entity_id}\n${rule.gesture}`;
    const bucket = index.get(key);
    if (bucket) bucket.push(rule);
    else index.set(key, [rule]);
  }

  const headRow = el("tr");
  headRow.append(el("th", { class: "row-head corner", attrs: { scope: "col" }, text: t("colButton") }));
  for (const gesture of columns) {
    headRow.append(el("th", { class: "gesture-col", attrs: { scope: "col" }, text: gestureLabel(gesture, lang) }));
  }
  const table = el("table", { class: "matrix" }, el("thead", {}, headRow));

  const body = el("tbody");
  for (const group of groupDevices(snapshot, t)) {
    const groupHead = el("th", { class: "row-head", attrs: { scope: "rowgroup" } });
    groupHead.append(el("div", { class: "row-title", text: group.name }));
    if (group.hasYaml) {
      const badges = el("div", { class: "badges" });
      badges.append(badge("warning", t("yamlBadge"), t("yamlTitle")));
      groupHead.append(badges);
    }
    const groupRow = el("tr", { class: "group-row" }, groupHead);
    groupRow.append(el("td", { attrs: { colspan: String(columns.length) } }));
    body.append(groupRow);

    for (const entity of group.entities) {
      const row = el("tr", { class: entity.available ? "row" : "row row-unavailable" });
      row.append(buildRowHead(entity, options));
      for (const gesture of columns) {
        row.append(buildCell(entity, gesture, index.get(`${entity.entity_id}\n${gesture}`) ?? [], options));
      }
      body.append(row);
    }
  }
  table.append(body);

  const scrollLeft = host.scrollLeft;
  host.replaceChildren(table);
  host.scrollLeft = scrollLeft;
}

/** One delegated click / Enter / Space handler for all cells of `host`. */
export function attachMatrixHandlers(host: HTMLElement, handlers: MatrixHandlers): void {
  const resolve = (target: EventTarget | null): { entityId: string; gesture: string } | null => {
    if (!(target instanceof Element)) return null;
    const cell = target.closest("td.cell");
    if (cell === null || !host.contains(cell)) return null;
    if (cell.getAttribute("aria-disabled") === "true") return null;
    const entityId = cell.getAttribute("data-entity");
    const gesture = cell.getAttribute("data-gesture");
    return entityId && gesture ? { entityId, gesture } : null;
  };
  host.addEventListener("click", (event) => {
    const hit = resolve(event.target);
    if (hit) handlers.onCell(hit.entityId, hit.gesture);
  });
  host.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    const hit = resolve(event.target);
    if (!hit) return;
    event.preventDefault();
    handlers.onCell(hit.entityId, hit.gesture);
  });
}

/* ---- flash highlight ---- */

function prefersReducedMotion(): boolean {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Highlights `node` for ~1.5 s; grey when `muted` (ignored / suppressed). */
export function flashElement(node: HTMLElement, muted: boolean): void {
  node.classList.remove("flash", "flash-static", "flash-muted");
  if (muted) node.classList.add("flash-muted");
  if (prefersReducedMotion()) {
    // No animation: a steady outline that disappears after the same time.
    node.classList.add("flash-static");
    window.setTimeout(() => node.classList.remove("flash-static", "flash-muted"), FLASH_MS);
    return;
  }
  void node.offsetWidth; // restart the animation when the same cell fires again
  node.classList.add("flash");
  node.addEventListener(
    "animationend",
    () => node.classList.remove("flash", "flash-muted"),
    { once: true },
  );
}

/** Flashes the row of `entityId` and, when known, the cell of `gesture`. */
export function flashMatrix(
  host: HTMLElement,
  entityId: string,
  gesture: string | null,
  muted: boolean,
): void {
  for (const node of host.querySelectorAll<HTMLElement>("[data-entity]")) {
    if (node.dataset.entity !== entityId) continue;
    const isRowHead = node.classList.contains("row-head");
    if (!isRowHead && node.dataset.gesture !== gesture) continue;
    flashElement(node, muted);
  }
}
