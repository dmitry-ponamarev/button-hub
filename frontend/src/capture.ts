/**
 * Live capture: the store that keeps the last events of the
 * `button_hub/capture` subscription and the view that renders them.
 */

import { el, fill, type Child } from "./dom";
import { gestureLabel, type Lang, type TFunction } from "./strings";
import type { CaptureInit, CapturePayload, CapturedEvent } from "./types";

export const MAX_CAPTURE_EVENTS = 20;

/** The first callback carries the initial payload; it has no `kind`. */
export function isCaptureInit(message: CapturePayload): message is CaptureInit {
  return Array.isArray((message as CaptureInit).events);
}

export type CaptureListener = (event: CapturedEvent | undefined) => void;

/** `enabled` is null until the first payload arrives. */
export class CaptureStore {
  enabled: boolean | null = null;
  events: CapturedEvent[] = [];
  private readonly listeners = new Set<CaptureListener>();

  subscribe(listener: CaptureListener): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  reset(): void {
    this.enabled = null;
    this.events = [];
    this.emit(undefined);
  }

  /** Applies one subscription message; returns the new event, if any. */
  handle(message: CapturePayload): CapturedEvent | undefined {
    if (isCaptureInit(message)) {
      this.enabled = message.enabled === true;
      this.events = message.events.slice(0, MAX_CAPTURE_EVENTS);
      this.emit(undefined);
      return undefined;
    }
    if (message.kind === "state") {
      this.enabled = message.enabled === true;
      this.emit(undefined);
      return undefined;
    }
    if (message.kind !== "event") return undefined;
    this.events.unshift(message);
    if (this.events.length > MAX_CAPTURE_EVENTS) this.events.length = MAX_CAPTURE_EVENTS;
    this.emit(message);
    return message;
  }

  private emit(event: CapturedEvent | undefined): void {
    for (const listener of this.listeners) listener(event);
  }
}

export interface CaptureViewOptions {
  t: TFunction;
  lang: Lang;
  enabled: boolean;
  error: string | null;
  open: boolean;
  onToggle(open: boolean): void;
  entityName(entityId: string): string;
}

export function formatTime(time: string, lang: Lang): string {
  const date = new Date(time);
  if (Number.isNaN(date.getTime())) return time;
  return date.toLocaleTimeString(lang === "ru" ? "ru-RU" : "en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

/** Ignored and suppressed events are shown grey, with a note. */
export function isMutedEvent(event: CapturedEvent): boolean {
  return event.ignored || event.suppressed;
}

export function gestureText(event: CapturedEvent, t: TFunction, lang: Lang): string {
  if (event.gesture === null) return event.ignored ? t("gestureIgnored") : "—";
  const label = gestureLabel(event.gesture, lang);
  return event.suppressed ? `${label} (${t("gestureSuppressed")})` : label;
}

function rulesText(event: CapturedEvent, t: TFunction): string {
  const executed = event.observer
    ? t("observerTag")
    : t("executed", { n: event.executed.length });
  return `${t("matched", { n: event.matched.length })} · ${executed}`;
}

function eventCells(event: CapturedEvent, options: CaptureViewOptions): Child[] {
  const { t, lang } = options;
  return [
    el("td", { class: "num", text: formatTime(event.time, lang) }),
    el("td", {}, el("span", { text: options.entityName(event.entity_id) }), el("span", { class: "muted", text: ` ${event.entity_id}` })),
    el("td", {}, el("code", { text: event.event_type }), event.press_count === null ? null : el("span", { class: "count", text: `×${event.press_count}` })),
    el("td", { text: gestureText(event, t, lang) }),
    el("td", { text: rulesText(event, t) }),
  ];
}

/** Renders the "last press" line, the notes and the collapsible log. */
export function renderCapture(
  host: HTMLElement,
  events: readonly CapturedEvent[],
  options: CaptureViewOptions,
): void {
  const { t, lang } = options;
  const last = events[0];
  const nodes: Child[] = [];

  const line = el("div", {
    class: last !== undefined && isMutedEvent(last) ? "last-press muted" : "last-press",
  });
  line.append(el("span", { class: "lp-label", text: `${t("captureTitle")}:` }));
  if (last !== undefined) {
    line.append(
      el("span", { class: "lp-time", text: formatTime(last.time, lang) }),
      el("span", { class: "lp-entity" },
        el("span", { text: options.entityName(last.entity_id) }),
        el("span", { class: "lp-id", text: ` ${last.entity_id}` }),
      ),
      el("span", { class: "lp-event" },
        el("code", { text: last.event_type }),
        last.press_count === null ? null : el("span", { class: "count", text: `×${last.press_count}` }),
      ),
      el("span", { class: "lp-arrow", attrs: { "aria-hidden": "true" }, text: "→" }),
      el("span", { class: "lp-gesture", text: gestureText(last, t, lang) }),
      el("span", { class: "lp-matched", text: rulesText(last, t) }),
    );
  } else {
    line.append(el("span", { class: "muted", text: t("captureEmpty") }));
  }
  nodes.push(line);

  if (!options.enabled) {
    nodes.push(el("div", { class: "capture-note", text: t("captureDisabled") }));
  }
  if (options.error !== null) {
    nodes.push(
      el("div", {
        class: "capture-note error",
        attrs: { role: "alert" },
        text: t("captureError", { error: options.error }),
      }),
    );
  }

  if (events.length > 0) {
    const details = el("details", { class: "log", props: { open: options.open } });
    details.append(el("summary", { text: t("logSummary", { n: events.length }) }));
    const head = el("tr");
    for (const key of ["colTime", "colEntity", "colEvent", "colGesture", "colRules"] as const) {
      head.append(el("th", { attrs: { scope: "col" }, text: t(key) }));
    }
    const body = el("tbody");
    for (const event of events) {
      body.append(el("tr", { class: isMutedEvent(event) ? "muted" : "" }, ...eventCells(event, options)));
    }
    const table = el("table", { class: "log-table" }, el("thead", {}, head), body);
    details.append(el("div", { class: "log-scroll" }, table));
    details.addEventListener("toggle", () => options.onToggle(details.open));
    nodes.push(details);
  }

  fill(host, ...nodes);
}
