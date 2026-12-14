/**
 * Small DOM helpers. Nothing here touches `document` at module level, so the
 * bundle can be imported in Node for a smoke test.
 */

export type Child = Node | string | null | false;

export type AttrValue = string | number | boolean | null | undefined;

export interface ElementOptions<K extends keyof HTMLElementTagNameMap> {
  class?: string;
  text?: string;
  attrs?: Record<string, AttrValue>;
  dataset?: Record<string, string>;
  props?: Partial<HTMLElementTagNameMap[K]>;
  on?: {
    [E in keyof HTMLElementEventMap]?: (event: HTMLElementEventMap[E]) => void;
  };
}

/** `el("div", { class: "x" }, child, "text")` */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  options: ElementOptions<K> = {},
  ...children: (Child | undefined)[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (options.class) node.className = options.class;
  if (options.text !== undefined) node.textContent = options.text;
  if (options.attrs) {
    for (const [name, value] of Object.entries(options.attrs)) {
      if (value === false || value === null || value === undefined) continue;
      node.setAttribute(name, value === true ? "" : String(value));
    }
  }
  if (options.dataset) {
    for (const [name, value] of Object.entries(options.dataset)) node.dataset[name] = value;
  }
  if (options.props) Object.assign(node, options.props);
  if (options.on) {
    for (const [name, handler] of Object.entries(options.on)) {
      if (handler) node.addEventListener(name, handler as EventListener);
    }
  }
  append(node, ...children);
  return node;
}

function isPresent(child: Child | undefined): child is Node | string {
  return child !== null && child !== undefined && child !== false;
}

/** `append` that skips null / false / undefined children. */
export function append(node: ParentNode, ...children: (Child | undefined)[]): void {
  node.append(...children.filter(isPresent));
}

/** `replaceChildren` that skips null / false / undefined children. */
export function fill(node: Element, ...children: (Child | undefined)[]): void {
  node.replaceChildren(...children.filter(isPresent));
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Text of a rejected `callWS` (the server error) or of any other thrown value. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message) return error.message;
  if (typeof error === "string" && error) return error;
  return String(error);
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/** Focusable descendants that are not inside a `[hidden]` subtree. */
export function focusableElements(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
    (node) => node.closest("[hidden]") === null,
  );
}

/** Deepest focused element of the tree `node` belongs to. */
export function activeElementOf(node: Node): HTMLElement | null {
  const root = node.getRootNode() as ShadowRoot | Document;
  const active: Element | null = root.activeElement;
  return active instanceof HTMLElement ? active : null;
}
