/* button_hub panel - generated from frontend/src, do not edit by hand */
/**
 * WebSocket calls of the `button_hub` contract.
 *
 * `hass.callWS` adds the request id itself and resolves with `result`; it
 * rejects with an Error whose `message` is the server error text.
 */
let nextId = 1;
class ButtonHubApi {
    constructor(hass) {
        this.hass = hass;
    }
    call(type, params = {}) {
        return this.hass.callWS({ id: nextId++, type, ...params });
    }
    /** `button_hub/rules` — available to every user. */
    fetchSnapshot() {
        return this.call("button_hub/rules");
    }
    /** `button_hub/capture` — available to every user. */
    subscribeCapture(callback) {
        return this.hass.connection.subscribeMessage(callback, {
            type: "button_hub/capture",
        });
    }
    /** `button_hub/simulate` — admin only. */
    simulate(entityId, eventType, pressCount) {
        const params = { entity_id: entityId, event_type: eventType };
        if (pressCount !== null)
            params.press_count = pressCount;
        return this.call("button_hub/simulate", params);
    }
    /** `button_hub/rule/save` — admin only. `id` present = update, absent = create. */
    saveRule(rule) {
        return this.call("button_hub/rule/save", { rule });
    }
    /** `button_hub/rule/delete` — admin only. */
    deleteRule(ruleId) {
        return this.call("button_hub/rule/delete", { rule_id: ruleId });
    }
    /** `button_hub/rule/copy` — admin only. */
    copyRules(ruleIds, entityIds) {
        return this.call("button_hub/rule/copy", {
            rule_ids: ruleIds,
            entity_ids: entityIds,
        });
    }
}

/**
 * Small DOM helpers. Nothing here touches `document` at module level, so the
 * bundle can be imported in Node for a smoke test.
 */
/** `el("div", { class: "x" }, child, "text")` */
function el(tag, options = {}, ...children) {
    const node = document.createElement(tag);
    if (options.class)
        node.className = options.class;
    if (options.text !== undefined)
        node.textContent = options.text;
    if (options.attrs) {
        for (const [name, value] of Object.entries(options.attrs)) {
            if (value === false || value === null || value === undefined)
                continue;
            node.setAttribute(name, value === true ? "" : String(value));
        }
    }
    if (options.dataset) {
        for (const [name, value] of Object.entries(options.dataset))
            node.dataset[name] = value;
    }
    if (options.props)
        Object.assign(node, options.props);
    if (options.on) {
        for (const [name, handler] of Object.entries(options.on)) {
            if (handler)
                node.addEventListener(name, handler);
        }
    }
    append(node, ...children);
    return node;
}
function isPresent(child) {
    return child !== null && child !== undefined && child !== false;
}
/** `append` that skips null / false / undefined children. */
function append(node, ...children) {
    node.append(...children.filter(isPresent));
}
/** `replaceChildren` that skips null / false / undefined children. */
function fill(node, ...children) {
    node.replaceChildren(...children.filter(isPresent));
}
function isRecord(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
}
/** Text of a rejected `callWS` (the server error) or of any other thrown value. */
function errorMessage(error) {
    if (error instanceof Error && error.message)
        return error.message;
    if (typeof error === "string" && error)
        return error;
    return String(error);
}
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';
/** Focusable descendants that are not inside a `[hidden]` subtree. */
function focusableElements(root) {
    return Array.from(root.querySelectorAll(FOCUSABLE)).filter((node) => node.closest("[hidden]") === null);
}
/** Deepest focused element of the tree `node` belongs to. */
function activeElementOf(node) {
    const root = node.getRootNode();
    const active = root.activeElement;
    return active instanceof HTMLElement ? active : null;
}

/**
 * All UI text. The language comes from `hass.language`; anything unknown falls
 * back to English.
 */
const en = {
    title: "Wireless switch hub",
    refresh: "Refresh",
    refreshing: "Refreshing…",
    loading: "Loading…",
    statRemotes: "Remotes",
    statButtons: "Buttons",
    statRules: "Rules",
    statProblems: "Problems",
    observerBanner: "Observer mode: actions are not executed",
    loadError: "Could not load the data: {error}",
    retry: "Retry",
    matrixTitle: "Gesture matrix",
    matrixHint: "Click a cell to create or edit a rule for that gesture.",
    colButton: "Button",
    gesture_single: "Single",
    gesture_double: "Double",
    gesture_triple: "Triple",
    gesture_long: "Long",
    gesture_release: "Release",
    noDevice: "No device",
    yamlBadge: "YAML automation",
    yamlTitle: "A YAML automation already triggers this device. Check that actions do not run twice.",
    unavailable: "unavailable",
    notButton: "not button",
    notButtonTitle: "The device class of this entity is not button.",
    conflictBadge: "conflict",
    unknownGestures: "gestures unknown",
    unknownGesturesTitle: "The gestures this entity can emit are not known.",
    rulesForms: "rule|rules|rules",
    stepsForms: "step|steps|steps",
    ruleOff: "disabled",
    cellCreate: "Create a rule: {entity} · {gesture}",
    actionsNone: "no actions",
    captureTitle: "Last press",
    captureEmpty: "No presses yet.",
    captureDisabled: "Event capture is disabled on the server.",
    captureError: "Could not subscribe to the event capture: {error}",
    logSummary: "Event log ({n})",
    colTime: "Time",
    colEntity: "Button",
    colEvent: "Event",
    colGesture: "Gesture",
    colRules: "Rules",
    gestureIgnored: "ignored",
    gestureSuppressed: "cancelled",
    matched: "rules matched: {n}",
    executed: "executed: {n}",
    observerTag: "observer",
    emptyTitle: "No switches found",
    emptyText: "The hub works with event entities whose device class is button (ZHA, Zigbee2MQTT, MQTT). None were found.",
    emptyHint: "Add a remote, wait until it shows up in Home Assistant, then press “Refresh”.",
    problemsTitle: "Problems",
    orphansTitle: "Rules without an entity",
    orphansHint: "The entity a rule refers to no longer exists.",
    conflictsTitle: "Conflicts",
    conflictsHint: "Several rules react to the same press.",
    conflictItem: "{entity} · {gesture}{count}",
    delete: "Delete",
    confirm: "Confirm",
    deleteError: "Could not delete: {error}",
    editorNew: "New rule",
    editorEdit: "Rule",
    pickerTitle: "Rules for the “{gesture}” gesture",
    pickerHint: "Pick a rule to edit, or create a new one.",
    createNew: "Create a new rule",
    backToList: "Back to the list",
    fieldName: "Name",
    namePlaceholder: "Optional",
    fieldGesture: "Gesture",
    fieldPressCount: "Press count",
    pressCountAny: "Empty — any",
    fieldMode: "Mode",
    mode_single: "Single",
    mode_restart: "Restart",
    mode_queued: "Queued",
    mode_parallel: "Parallel",
    fieldMaxExceeded: "When the limit is exceeded",
    fieldEnabled: "Enabled",
    actionsLegend: "Action",
    advancedMode: "Advanced mode (JSON)",
    serviceLabel: "Service",
    servicePlaceholder: "— select a service —",
    serviceFilter: "Filter by service name",
    targetLabel: "Targets",
    targetHint: "Select one or more entities (Ctrl/Cmd + click).",
    targetNone: "Select a service first — the list of targets appears here.",
    targetFilter: "Filter by name or entity_id",
    targetSelected: "Selected: {n}",
    dataLabel: "Data (JSON)",
    dataHint: 'Optional. For example: {"brightness_pct": 50}',
    actionsJsonLabel: "Actions (JSON, advanced mode)",
    conditionsSummary: "Conditions (JSON, advanced mode)",
    conditionsLabel: "Conditions (JSON)",
    conditionsHint: 'Empty — no conditions. For example: [{"condition": "state", "entity_id": "binary_sensor.night", "state": "on"}]',
    errorJson: "Invalid JSON: {error}",
    errorDataObject: "Data must be a JSON object.",
    errorActionsArray: "Actions must be an array of JSON objects.",
    errorConditionsArray: "Conditions must be an array of JSON objects.",
    errorNoService: "Select a service.",
    errorPressCount: "The press count must be a whole number of at least 1.",
    errorAdvancedNotPlain: "The JSON is not exactly one service call. Keep advanced mode or fix the JSON.",
    save: "Save",
    saving: "Saving…",
    cancel: "Cancel",
    close: "Close",
    deleteConfirm: "Delete the rule “{name}”?",
    deleteYes: "Yes, delete",
    deleting: "Deleting…",
    copyToOthers: "Copy to other remotes",
    copySavedTitle: "The saved version of the rule is copied.",
    readOnlyNote: "Only administrators can change rules.",
    unknownService: "unknown service",
    simulate: "Simulate press",
    simulateTitle: "Shows which rules would match; nothing is executed.",
    simulateNoEvent: "The event type of this gesture is unknown — simulation is not available.",
    simulateResult: "Gesture: {gesture} · rules matched: {n}",
    simulateIgnored: "Such an event is ignored.",
    simulateCondPassed: "conditions passed",
    simulateCondFailed: "conditions not met",
    simulateCondUnknown: "conditions not evaluated",
    simulateRuleOff: "disabled",
    simulateError: "Could not simulate: {error}",
    saveError: "Could not save: {error}",
    copyTitle: "Copy rule",
    copySource: "Source: {rule} · {entity} · {gesture}",
    copyHint: "The rule is copied to the selected buttons with the same label.",
    copyNone: "No other remote has a button “{label}” that supports the “{gesture}” gesture.",
    copyNoLabel: "The button label could not be determined — copying is not available.",
    copyHasRule: "already has a rule for this gesture",
    copyAction: "Copy",
    copying: "Copying…",
    copyCreated: "Rules created: {n}",
    copySkipped: "Skipped: {n}",
    reason_label_mismatch: "different button",
    reason_gesture_unsupported: "gesture not supported",
    reason_duplicate: "a rule for this gesture already exists",
    reason_same_entity: "same entity",
    reason_source_missing: "source rule not found",
    reason_target_missing: "entity not found",
    reason_unknown: "reason: {reason}",
    copyError: "Could not copy: {error}",
};
const ru = {
    title: "Центр беспроводных выключателей",
    refresh: "Обновить",
    refreshing: "Обновление…",
    loading: "Загрузка…",
    statRemotes: "Пультов",
    statButtons: "Кнопок",
    statRules: "Правил",
    statProblems: "Проблем",
    observerBanner: "Режим наблюдателя: действия не выполняются",
    loadError: "Не удалось загрузить данные: {error}",
    retry: "Повторить",
    matrixTitle: "Матрица жестов",
    matrixHint: "Нажмите на ячейку, чтобы создать или изменить правило для выбранного жеста.",
    colButton: "Кнопка",
    gesture_single: "Одиночное",
    gesture_double: "Двойное",
    gesture_triple: "Тройное",
    gesture_long: "Долгое",
    gesture_release: "Отпускание",
    noDevice: "Без устройства",
    yamlBadge: "YAML-автоматизация",
    yamlTitle: "Для этого устройства уже есть YAML-автоматизация. Проверьте, не выполняются ли действия дважды.",
    unavailable: "недоступно",
    notButton: "не button",
    notButtonTitle: "device_class этой сущности не равен button.",
    conflictBadge: "конфликт",
    unknownGestures: "жесты не определены",
    unknownGesturesTitle: "Не удалось определить, какие жесты выдаёт эта сущность.",
    rulesForms: "правило|правила|правил",
    stepsForms: "шаг|шага|шагов",
    ruleOff: "выключено",
    cellCreate: "Создать правило: {entity} · {gesture}",
    actionsNone: "нет действий",
    captureTitle: "Последнее нажатие",
    captureEmpty: "Нажатий пока не было.",
    captureDisabled: "Захват событий выключен на сервере.",
    captureError: "Не удалось подписаться на захват событий: {error}",
    logSummary: "Журнал событий ({n})",
    colTime: "Время",
    colEntity: "Кнопка",
    colEvent: "Событие",
    colGesture: "Жест",
    colRules: "Правила",
    gestureIgnored: "игнорируется",
    gestureSuppressed: "отменён",
    matched: "совпало правил: {n}",
    executed: "выполнено: {n}",
    observerTag: "наблюдатель",
    emptyTitle: "Выключатели не найдены",
    emptyText: "Центр работает с сущностями event с device class button (ZHA, Zigbee2MQTT, MQTT). Таких сущностей сейчас нет.",
    emptyHint: "Добавьте пульт, дождитесь, пока он появится в Home Assistant, и нажмите «Обновить».",
    problemsTitle: "Проблемы",
    orphansTitle: "Правила без сущности",
    orphansHint: "Сущность, на которую ссылается правило, больше не существует.",
    conflictsTitle: "Конфликты",
    conflictsHint: "Несколько правил срабатывают на одно и то же нажатие.",
    conflictItem: "{entity} · {gesture}{count}",
    delete: "Удалить",
    confirm: "Подтвердить",
    deleteError: "Не удалось удалить: {error}",
    editorNew: "Новое правило",
    editorEdit: "Правило",
    pickerTitle: "Правила для жеста «{gesture}»",
    pickerHint: "Выберите правило для редактирования или создайте новое.",
    createNew: "Создать новое правило",
    backToList: "К списку",
    fieldName: "Название",
    namePlaceholder: "Необязательно",
    fieldGesture: "Жест",
    fieldPressCount: "Количество нажатий",
    pressCountAny: "Пусто — любое",
    fieldMode: "Режим",
    mode_single: "Один раз",
    mode_restart: "Перезапуск",
    mode_queued: "В очереди",
    mode_parallel: "Параллельно",
    fieldMaxExceeded: "При превышении лимита",
    fieldEnabled: "Включено",
    actionsLegend: "Действие",
    advancedMode: "Расширенный режим (JSON)",
    serviceLabel: "Служба",
    servicePlaceholder: "— выберите службу —",
    serviceFilter: "Фильтр по названию службы",
    targetLabel: "Цели",
    targetHint: "Выберите одну или несколько сущностей (Ctrl/Cmd + клик).",
    targetNone: "Сначала выберите службу — список целей появится здесь.",
    targetFilter: "Фильтр по названию или entity_id",
    targetSelected: "Выбрано: {n}",
    dataLabel: "Данные (JSON)",
    dataHint: "Необязательно. Например: {\"brightness_pct\": 50}",
    actionsJsonLabel: "Действия (JSON, расширенный режим)",
    conditionsSummary: "Условия (JSON, расширенный режим)",
    conditionsLabel: "Условия (JSON)",
    conditionsHint: "Пусто — без условий. Например: [{\"condition\": \"state\", \"entity_id\": \"binary_sensor.night\", \"state\": \"on\"}]",
    errorJson: "Некорректный JSON: {error}",
    errorDataObject: "Данные должны быть JSON-объектом.",
    errorActionsArray: "Действия должны быть массивом JSON-объектов.",
    errorConditionsArray: "Условия должны быть массивом JSON-объектов.",
    errorNoService: "Выберите службу.",
    errorPressCount: "Количество нажатий должно быть целым числом не меньше 1.",
    errorAdvancedNotPlain: "В JSON не ровно один вызов службы. Оставьте расширенный режим или исправьте JSON.",
    save: "Сохранить",
    saving: "Сохранение…",
    cancel: "Отмена",
    close: "Закрыть",
    deleteConfirm: "Удалить правило «{name}»?",
    deleteYes: "Да, удалить",
    deleting: "Удаление…",
    copyToOthers: "Скопировать на другие пульты",
    copySavedTitle: "Копируется сохранённая версия правила.",
    readOnlyNote: "Только администраторы могут изменять правила.",
    unknownService: "неизвестная служба",
    simulate: "Симулировать нажатие",
    simulateTitle: "Показывает, какие правила сработают, но не выполняет действия.",
    simulateNoEvent: "Для этого жеста неизвестен тип события — симуляция недоступна.",
    simulateResult: "Жест: {gesture} · совпало правил: {n}",
    simulateIgnored: "Такое событие игнорируется.",
    simulateCondPassed: "условия выполнены",
    simulateCondFailed: "условия не выполнены",
    simulateCondUnknown: "условия не проверялись",
    simulateRuleOff: "выключено",
    simulateError: "Не удалось симулировать: {error}",
    saveError: "Не удалось сохранить: {error}",
    copyTitle: "Копирование правила",
    copySource: "Источник: {rule} · {entity} · {gesture}",
    copyHint: "Правило будет скопировано на выбранные кнопки с тем же названием.",
    copyNone: "Нет других пультов с кнопкой «{label}», поддерживающей жест «{gesture}».",
    copyNoLabel: "Не удалось определить название кнопки — копирование недоступно.",
    copyHasRule: "уже есть правило для этого жеста",
    copyAction: "Скопировать",
    copying: "Копирование…",
    copyCreated: "Создано правил: {n}",
    copySkipped: "Пропущено: {n}",
    reason_label_mismatch: "другая кнопка",
    reason_gesture_unsupported: "жест не поддерживается",
    reason_duplicate: "уже есть правило для этого жеста",
    reason_same_entity: "та же сущность",
    reason_source_missing: "исходное правило не найдено",
    reason_target_missing: "сущность не найдена",
    reason_unknown: "причина: {reason}",
    copyError: "Не удалось скопировать: {error}",
};
function isKey(value) {
    return Object.prototype.hasOwnProperty.call(en, value);
}
function pickLang(language) {
    const base = (language ?? "").split("-")[0]?.toLowerCase();
    return base === "ru" ? "ru" : "en";
}
function makeT(lang) {
    const dict = lang === "ru" ? ru : en;
    return (key, params) => {
        let text = dict[key] ?? en[key] ?? key;
        if (params) {
            for (const [name, value] of Object.entries(params)) {
                text = text.replaceAll(`{${name}}`, String(value));
            }
        }
        return text;
    };
}
/** Russian has three plural forms; English reuses the third one as "many". */
function plural(lang, count, forms) {
    if (lang !== "ru")
        return count === 1 ? forms[0] : forms[2];
    const abs = Math.abs(count) % 100;
    const last = abs % 10;
    if (abs > 10 && abs < 20)
        return forms[2];
    if (last > 1 && last < 5)
        return forms[1];
    if (last === 1)
        return forms[0];
    return forms[2];
}
function splitForms(value) {
    const [one, few, many] = value.split("|");
    return [one ?? value, few ?? value, many ?? value];
}
function rulesWord(lang, count) {
    return plural(lang, count, splitForms(lang === "ru" ? ru.rulesForms : en.rulesForms));
}
function stepsWord(lang, count) {
    return plural(lang, count, splitForms(lang === "ru" ? ru.stepsForms : en.stepsForms));
}
/** Canonical gestures get a localized name; `raw:*` keeps its token. */
function gestureLabel(gesture, lang) {
    const key = `gesture_${gesture}`;
    if (isKey(key))
        return lang === "ru" ? ru[key] : en[key];
    return gesture;
}
/** Server token of a `skipped` item -> text. */
function reasonText(reason, t) {
    const key = `reason_${reason}`;
    return isKey(key) ? t(key) : t("reason_unknown", { reason });
}

/**
 * Live capture: the store that keeps the last events of the
 * `button_hub/capture` subscription and the view that renders them.
 */
const MAX_CAPTURE_EVENTS = 20;
/** The first callback carries the initial payload; it has no `kind`. */
function isCaptureInit(message) {
    return Array.isArray(message.events);
}
/** `enabled` is null until the first payload arrives. */
class CaptureStore {
    constructor() {
        this.enabled = null;
        this.events = [];
        this.listeners = new Set();
    }
    subscribe(listener) {
        this.listeners.add(listener);
        return () => {
            this.listeners.delete(listener);
        };
    }
    reset() {
        this.enabled = null;
        this.events = [];
        this.emit(undefined);
    }
    /** Applies one subscription message; returns the new event, if any. */
    handle(message) {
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
        if (message.kind !== "event")
            return undefined;
        this.events.unshift(message);
        if (this.events.length > MAX_CAPTURE_EVENTS)
            this.events.length = MAX_CAPTURE_EVENTS;
        this.emit(message);
        return message;
    }
    emit(event) {
        for (const listener of this.listeners)
            listener(event);
    }
}
function formatTime(time, lang) {
    const date = new Date(time);
    if (Number.isNaN(date.getTime()))
        return time;
    return date.toLocaleTimeString(lang === "ru" ? "ru-RU" : "en-GB", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
    });
}
/** Ignored and suppressed events are shown grey, with a note. */
function isMutedEvent(event) {
    return event.ignored || event.suppressed;
}
function gestureText(event, t, lang) {
    if (event.gesture === null)
        return event.ignored ? t("gestureIgnored") : "—";
    const label = gestureLabel(event.gesture, lang);
    return event.suppressed ? `${label} (${t("gestureSuppressed")})` : label;
}
function rulesText(event, t) {
    const executed = event.observer
        ? t("observerTag")
        : t("executed", { n: event.executed.length });
    return `${t("matched", { n: event.matched.length })} · ${executed}`;
}
function eventCells(event, options) {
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
function renderCapture(host, events, options) {
    const { t, lang } = options;
    const last = events[0];
    const nodes = [];
    const line = el("div", {
        class: last !== undefined && isMutedEvent(last) ? "last-press muted" : "last-press",
    });
    line.append(el("span", { class: "lp-label", text: `${t("captureTitle")}:` }));
    if (last !== undefined) {
        line.append(el("span", { class: "lp-time", text: formatTime(last.time, lang) }), el("span", { class: "lp-entity" }, el("span", { text: options.entityName(last.entity_id) }), el("span", { class: "lp-id", text: ` ${last.entity_id}` })), el("span", { class: "lp-event" }, el("code", { text: last.event_type }), last.press_count === null ? null : el("span", { class: "count", text: `×${last.press_count}` })), el("span", { class: "lp-arrow", attrs: { "aria-hidden": "true" }, text: "→" }), el("span", { class: "lp-gesture", text: gestureText(last, t, lang) }), el("span", { class: "lp-matched", text: rulesText(last, t) }));
    }
    else {
        line.append(el("span", { class: "muted", text: t("captureEmpty") }));
    }
    nodes.push(line);
    if (!options.enabled) {
        nodes.push(el("div", { class: "capture-note", text: t("captureDisabled") }));
    }
    if (options.error !== null) {
        nodes.push(el("div", {
            class: "capture-note error",
            attrs: { role: "alert" },
            text: t("captureError", { error: options.error }),
        }));
    }
    if (events.length > 0) {
        const details = el("details", { class: "log", props: { open: options.open } });
        details.append(el("summary", { text: t("logSummary", { n: events.length }) }));
        const head = el("tr");
        for (const key of ["colTime", "colEntity", "colEvent", "colGesture", "colRules"]) {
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

/**
 * The gesture matrix: one row per switch entity (grouped by device), one column
 * per gesture, one cell per (entity, gesture).
 */
const CANONICAL_GESTURES = [
    "single",
    "double",
    "triple",
    "long",
    "release",
];
const RAW_PREFIX = "raw:";
const FLASH_MS = 1500;
function isRawGesture(gesture) {
    return gesture.startsWith(RAW_PREFIX);
}
/**
 * Canonical gestures followed by every `raw:*` gesture that occurs anywhere in
 * the snapshot (entity options or rules), sorted.
 */
function collectColumns(snapshot) {
    const raw = new Set();
    const add = (gesture) => {
        if (isRawGesture(gesture))
            raw.add(gesture);
    };
    for (const device of snapshot.switches) {
        for (const entity of device.entities) {
            for (const option of entity.gestures)
                add(option.gesture);
        }
    }
    for (const rule of snapshot.rules)
        add(rule.gesture);
    return [...CANONICAL_GESTURES, ...[...raw].sort()];
}
/** An entity supports a gesture name when any of its options carries that name. */
function supportsGesture(entity, gesture) {
    return entity.gestures.some((option) => option.gesture === gesture);
}
function rulesFor(rules, entityId, gesture) {
    return rules.filter((rule) => rule.entity_id === entityId && rule.gesture === gesture);
}
function ruleDisplayName(rule, lang) {
    return rule.name.trim() || gestureLabel(rule.gesture, lang);
}
const SERVICE_RE = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const PLAIN_KEYS = new Set(["action", "service", "target", "data", "entity_id"]);
function toIdList(value) {
    if (typeof value === "string")
        return [value];
    if (Array.isArray(value) && value.every((item) => typeof item === "string")) {
        return value;
    }
    return null;
}
/**
 * Returns the parts of a single plain service call
 * (`{ action, target: { entity_id }, data }`, or the legacy `service` /
 * top-level `entity_id` spelling), or null for anything richer (`if`,
 * `choose`, `sequence`, several steps, `area_id` targets, ...).
 */
function parsePlainServiceCall(action) {
    if (!isRecord(action))
        return null;
    if ("action" in action && typeof action.action !== "string")
        return null;
    if ("service" in action && typeof action.service !== "string")
        return null;
    const name = typeof action.action === "string"
        ? action.action
        : typeof action.service === "string"
            ? action.service
            : null;
    if (name === null || !SERVICE_RE.test(name))
        return null;
    if (Object.keys(action).some((key) => !PLAIN_KEYS.has(key)))
        return null;
    const hasTarget = "target" in action;
    const hasTopIds = "entity_id" in action;
    if (hasTarget && hasTopIds)
        return null;
    let entityIds = [];
    if (hasTarget) {
        const target = action.target;
        if (!isRecord(target))
            return null;
        const keys = Object.keys(target);
        if (keys.length !== 1 || keys[0] !== "entity_id")
            return null;
        const ids = toIdList(target.entity_id);
        if (ids === null)
            return null;
        entityIds = ids;
    }
    else if (hasTopIds) {
        const ids = toIdList(action.entity_id);
        if (ids === null)
            return null;
        entityIds = ids;
    }
    let data = null;
    if ("data" in action) {
        if (!isRecord(action.data))
            return null;
        data = action.data;
    }
    return { action: name, entityIds, data };
}
/** `{ action, target?, data? }` — `target` and `data` are omitted when empty. */
function buildServiceCall(call) {
    const action = { action: call.action };
    if (call.entityIds.length > 0)
        action.target = { entity_id: [...call.entityIds] };
    if (call.data !== null && Object.keys(call.data).length > 0)
        action.data = call.data;
    return action;
}
function describeActions(actions, t, lang) {
    if (actions.length === 0)
        return t("actionsNone");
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
function groupDevices(snapshot, t) {
    const groups = [];
    const deviceLess = [];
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
function badge(kind, text, title) {
    return el("span", { class: `badge ${kind}`, attrs: title ? { title } : {}, text });
}
function buildRowHead(entity, options) {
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
    if (!entity.available)
        badges.append(badge("muted", t("unavailable")));
    if (!entity.is_button)
        badges.append(badge("muted", t("notButton"), t("notButtonTitle")));
    if (entity.has_conflict)
        badges.append(badge("error", t("conflictBadge")));
    if (entity.gestures.length === 0) {
        badges.append(badge("muted", t("unknownGestures"), t("unknownGesturesTitle")));
    }
    head.append(badges);
    return head;
}
function distinctCounts(rules) {
    const counts = new Set();
    for (const rule of rules) {
        if (rule.press_count !== null)
            counts.add(rule.press_count);
    }
    return [...counts].sort((a, b) => a - b);
}
function cellTitle(entity, rules, gesture, options) {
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
function buildCell(entity, gesture, rules, options) {
    const { lang, canWrite } = options;
    const supported = supportsGesture(entity, gesture);
    const classes = ["cell", supported ? "supported" : "unsupported"];
    if (rules.length === 0)
        classes.push("empty");
    else
        classes.push("has-rule");
    if (rules.length > 1)
        classes.push("conflict");
    if (rules.length > 0 && rules.every((rule) => !rule.enabled))
        classes.push("off");
    const cell = el("td", {
        class: classes.join(" "),
        dataset: { entity: entity.entity_id, gesture },
    });
    if (rules.length === 0) {
        if (supported && canWrite) {
            cell.append(el("span", { class: "plus", attrs: { "aria-hidden": "true" }, text: "+" }));
        }
    }
    else if (rules.length === 1) {
        const rule = rules[0];
        cell.append(el("span", { class: "rule-name", text: ruleDisplayName(rule, lang) }));
        if (rule.press_count !== null) {
            cell.append(el("span", { class: "count", text: `×${rule.press_count}` }));
        }
    }
    else {
        cell.append(el("span", {
            class: "rule-count",
            text: `${rules.length} ${rulesWord(lang, rules.length)}`,
        }));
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
    }
    else {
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
function renderMatrix(host, snapshot, options) {
    const { t, lang } = options;
    const columns = collectColumns(snapshot);
    const index = new Map();
    for (const rule of snapshot.rules) {
        const key = `${rule.entity_id}\n${rule.gesture}`;
        const bucket = index.get(key);
        if (bucket)
            bucket.push(rule);
        else
            index.set(key, [rule]);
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
function attachMatrixHandlers(host, handlers) {
    const resolve = (target) => {
        if (!(target instanceof Element))
            return null;
        const cell = target.closest("td.cell");
        if (cell === null || !host.contains(cell))
            return null;
        if (cell.getAttribute("aria-disabled") === "true")
            return null;
        const entityId = cell.getAttribute("data-entity");
        const gesture = cell.getAttribute("data-gesture");
        return entityId && gesture ? { entityId, gesture } : null;
    };
    host.addEventListener("click", (event) => {
        const hit = resolve(event.target);
        if (hit)
            handlers.onCell(hit.entityId, hit.gesture);
    });
    host.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" && event.key !== " ")
            return;
        const hit = resolve(event.target);
        if (!hit)
            return;
        event.preventDefault();
        handlers.onCell(hit.entityId, hit.gesture);
    });
}
/* ---- flash highlight ---- */
function prefersReducedMotion() {
    return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}
/** Highlights `node` for ~1.5 s; grey when `muted` (ignored / suppressed). */
function flashElement(node, muted) {
    node.classList.remove("flash", "flash-static", "flash-muted");
    if (muted)
        node.classList.add("flash-muted");
    if (prefersReducedMotion()) {
        // No animation: a steady outline that disappears after the same time.
        node.classList.add("flash-static");
        window.setTimeout(() => node.classList.remove("flash-static", "flash-muted"), FLASH_MS);
        return;
    }
    void node.offsetWidth; // restart the animation when the same cell fires again
    node.classList.add("flash");
    node.addEventListener("animationend", () => node.classList.remove("flash", "flash-muted"), { once: true });
}
/** Flashes the row of `entityId` and, when known, the cell of `gesture`. */
function flashMatrix(host, entityId, gesture, muted) {
    for (const node of host.querySelectorAll("[data-entity]")) {
        if (node.dataset.entity !== entityId)
            continue;
        const isRowHead = node.classList.contains("row-head");
        if (!isRowHead && node.dataset.gesture !== gesture)
            continue;
        flashElement(node, muted);
    }
}

/**
 * Copy dialog: copies one saved rule to the same button of other remotes.
 *
 * Candidates are the entities that sit on another device, carry the same
 * button `label` as the source and support the gesture. The backend has the
 * final say: whatever it refuses lands in `skipped` with a reason.
 */
function locate(snapshot, entityId) {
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
function findCopyTargets(snapshot, sourceEntityId, gesture) {
    const source = locate(snapshot, sourceEntityId);
    if (source === null || source.entity.label === "")
        return [];
    const targets = [];
    for (const device of snapshot.switches) {
        if (device.device_id === source.deviceId)
            continue;
        for (const entity of device.entities) {
            if (entity.entity_id === sourceEntityId)
                continue;
            if (entity.label !== source.entity.label)
                continue;
            if (!supportsGesture(entity, gesture))
                continue;
            targets.push({
                entity,
                deviceName: device.name,
                hasRule: rulesFor(snapshot.rules, entity.entity_id, gesture).length > 0,
            });
        }
    }
    return targets;
}
class CopyDialog {
    constructor(host, ctx) {
        this.host = host;
        this.ctx = ctx;
        this.overlay = null;
        this.returnFocus = null;
        this.busy = false;
    }
    get isOpen() {
        return this.overlay !== null;
    }
    /** The overlay element, for the focus trap. */
    get element() {
        return this.overlay;
    }
    open(rule) {
        const snapshot = this.ctx.snapshot;
        if (snapshot === null || !this.ctx.canWrite)
            return;
        const { t, lang } = this.ctx;
        const source = locate(snapshot, rule.entity_id);
        const targets = findCopyTargets(snapshot, rule.entity_id, rule.gesture);
        const ruleName = ruleDisplayName(rule, lang);
        const gesture = gestureLabel(rule.gesture, lang);
        const inputs = [];
        const list = el("div", { class: "copy-list" });
        for (const target of targets) {
            const input = el("input", {
                attrs: { type: "checkbox", value: target.entity.entity_id },
                props: { checked: true },
            });
            inputs.push(input);
            const name = target.entity.name || target.entity.entity_id;
            const sub = target.entity.entity_id + (target.hasRule ? ` · ${t("copyHasRule")}` : "");
            list.append(el("label", { class: "checkbox copy-item" }, input, el("span", { class: "copy-text" }, el("span", { text: target.deviceName ? `${target.deviceName} — ${name}` : name }), el("span", { class: "hint", text: sub }))));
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
                    if (entityIds.length === 0)
                        return;
                    void this._copy(rule, entityIds, { inputs, result, error, copyButton, closeButton });
                },
            },
        });
        copyButton.disabled = targets.length === 0;
        let emptyNote;
        if (source === null || source.entity.label === "") {
            emptyNote = t("copyNoLabel");
        }
        else if (targets.length === 0) {
            emptyNote = t("copyNone", { label: source.entity.label, gesture });
        }
        else {
            emptyNote = t("copyHint");
        }
        const body = el("div", { class: "dialog-body" }, el("div", {
            text: t("copySource", {
                rule: ruleName,
                entity: source === null ? rule.entity_id : source.entity.name || source.entity.entity_id,
                gesture,
            }),
        }), el("div", { class: "hint", text: emptyNote }), targets.length > 0 ? list : null, result, error);
        const dialog = el("div", {
            class: "dialog",
            attrs: { role: "dialog", "aria-modal": "true", "aria-labelledby": "bh-copy-title" },
        }, el("div", { class: "dialog-header" }, el("h2", { attrs: { id: "bh-copy-title" }, text: t("copyTitle") }), el("button", {
            class: "icon",
            attrs: { type: "button", "aria-label": t("close"), title: t("close") },
            text: "✕",
            on: { click: () => this.close() },
        })), body, el("div", { class: "dialog-footer" }, el("span", { class: "spacer" }), closeButton, copyButton));
        const wasOpen = this.overlay !== null;
        this._removeOverlay();
        if (!wasOpen)
            this.returnFocus = activeElementOf(this.host);
        const overlay = el("div", { class: "overlay second" }, dialog);
        this.host.append(overlay);
        this.overlay = overlay;
        (inputs[0] ?? copyButton).focus();
    }
    close() {
        if (this.busy)
            return;
        this._removeOverlay();
        const target = this.returnFocus;
        this.returnFocus = null;
        if (target !== null && target.isConnected)
            target.focus();
    }
    _removeOverlay() {
        this.overlay?.remove();
        this.overlay = null;
    }
    async _copy(rule, entityIds, ui) {
        const { t } = this.ctx;
        this.busy = true;
        ui.copyButton.disabled = true;
        ui.copyButton.textContent = t("copying");
        ui.closeButton.disabled = true;
        ui.error.hidden = true;
        try {
            const response = await this.ctx.api().copyRules([rule.id], entityIds);
            const nodes = [el("div", { text: t("copyCreated", { n: response.created.length }) })];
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
            for (const input of ui.inputs)
                input.disabled = true;
            ui.copyButton.hidden = true;
            ui.closeButton.textContent = t("close");
            await this.ctx.refresh();
        }
        catch (error) {
            ui.error.textContent = t("copyError", { error: errorMessage(error) });
            ui.error.hidden = false;
            ui.copyButton.disabled = false;
            ui.copyButton.textContent = t("copyAction");
        }
        finally {
            this.busy = false;
            if (ui.closeButton.isConnected)
                ui.closeButton.disabled = false;
        }
    }
}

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
const MODES = ["single", "restart", "queued", "parallel"];
const MAX_LEVELS = ["SILENT", "DEBUG", "INFO", "WARNING", "ERROR"];
/* ---- small helpers ---- */
function field(id, labelText, control, ...extra) {
    return el("div", { class: "field" }, el("label", { attrs: { for: id }, text: labelText }), control, ...extra);
}
function errorBox() {
    return el("div", { class: "field-error", attrs: { role: "alert", hidden: true } });
}
function setFieldError(control, box, message) {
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
function selectOptions(select, values, label, current) {
    const all = values.includes(current) ? values : [...values, current];
    select.replaceChildren(...all.map((value) => new Option(label(value), value, false, value === current)));
    select.value = current;
}
function parseJson(text) {
    try {
        return { value: JSON.parse(text), error: null };
    }
    catch (error) {
        return { value: undefined, error: errorMessage(error) };
    }
}
function isObjectArray(value) {
    return Array.isArray(value) && value.every(isRecord);
}
function domainOf(action) {
    const domain = action.split(".")[0];
    return action === "" || domain === undefined || domain === "" ? null : domain;
}
/** Raw event type to simulate `gesture` with, or null when unknown. */
function eventTypeFor(entity, gesture) {
    for (const option of entity.gestures) {
        if (option.gesture === gesture && option.event_types.length > 0) {
            return option.event_types[0] ?? null;
        }
    }
    const raw = gesture.slice(RAW_PREFIX.length);
    return isRawGesture(gesture) && raw !== "" ? raw : null;
}
function gestureChoices(entity, extra) {
    const choices = [];
    const seen = new Map();
    const add = (gesture) => {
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
    for (const gesture of extra)
        add(gesture);
    for (const choice of choices)
        choice.hints.sort((a, b) => a - b);
    return choices;
}
function serviceDisplayName(hass, domain, service, definition) {
    const key = `component.${domain}.services.${service}.name`;
    if (typeof hass.localize === "function") {
        const localized = hass.localize(key);
        if (localized && localized !== key)
            return localized;
    }
    return definition.name ?? definition.description ?? "";
}
function collectServices(hass) {
    if (hass === null)
        return [];
    const items = [];
    const services = hass.services ?? {};
    for (const domain of Object.keys(services).sort()) {
        const group = services[domain];
        if (!group)
            continue;
        for (const service of Object.keys(group).sort()) {
            const definition = group[service] ?? {};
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
function collectEntities(hass, domain, lang) {
    if (hass === null || domain === null)
        return [];
    const items = [];
    for (const [entityId, state] of Object.entries(hass.states ?? {})) {
        if (entityId.split(".")[0] !== domain)
            continue;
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
function fillOptions(select, items, filter, keep, placeholder) {
    const query = filter.trim().toLowerCase();
    const matching = query === "" ? items : items.filter((item) => item.search.includes(query));
    const fragment = document.createDocumentFragment();
    if (!select.multiple)
        fragment.append(new Option(placeholder, ""));
    const shown = new Set();
    for (const item of matching) {
        const option = new Option(item.label, item.value);
        if (item.title)
            option.title = item.title;
        if (keep.has(item.value))
            option.selected = true;
        shown.add(item.value);
        fragment.append(option);
    }
    for (const value of keep) {
        if (value === "" || shown.has(value))
            continue;
        const item = items.find((candidate) => candidate.value === value);
        const option = new Option(item?.label ?? value, value, false, true);
        fragment.append(option);
    }
    select.replaceChildren(fragment);
}
function preventEnterSubmit(event) {
    if (event.key === "Enter")
        event.preventDefault();
}
class RuleEditor {
    constructor(host, ctx) {
        this.host = host;
        this.ctx = ctx;
        this.overlay = null;
        this.state = null;
        this.refs = null;
        this.returnFocus = null;
        this.busy = false;
        this.advanced = false;
        this.services = [];
        this.targets = [];
        this.selectedService = "";
        this.selectedTargets = new Set();
    }
    get isOpen() {
        return this.overlay !== null;
    }
    /** The overlay element, for the focus trap. */
    get element() {
        return this.overlay;
    }
    /** Opens the editor for one cell of the matrix. */
    open(entity, gesture) {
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
    close() {
        if (this.busy)
            return;
        this._removeOverlay();
        this.state = null;
        const target = this.returnFocus;
        this.returnFocus = null;
        if (target !== null && target.isConnected)
            target.focus();
    }
    /* ---- rendering ---- */
    _render() {
        const state = this.state;
        if (state === null)
            return;
        if (this.overlay === null)
            this.returnFocus = activeElementOf(this.host);
        this._removeOverlay();
        const overlay = el("div", { class: "overlay" });
        overlay.append(state.view === "pick" ? this._buildPicker(state) : this._buildForm(state));
        this.host.append(overlay);
        this.overlay = overlay;
        this._focusFirst();
    }
    _removeOverlay() {
        this.overlay?.remove();
        this.overlay = null;
        this.refs = null;
    }
    _focusFirst() {
        const overlay = this.overlay;
        if (overlay === null)
            return;
        const preferred = this.refs !== null ? this.refs.name : overlay.querySelector(".picker-item");
        if (preferred !== null && !preferred.disabled) {
            preferred.focus();
            return;
        }
        focusableElements(overlay)[0]?.focus();
    }
    _header(titleText) {
        const label = this.ctx.t("close");
        return el("div", { class: "dialog-header" }, el("h2", { attrs: { id: "bh-editor-title" }, text: titleText }), el("button", {
            class: "icon",
            attrs: { type: "button", "aria-label": label, title: label },
            text: "✕",
            on: { click: () => this.close() },
        }));
    }
    _showRule(rule) {
        const state = this.state;
        if (state === null)
            return;
        state.rule = rule;
        state.view = "form";
        this._render();
    }
    _buildPicker(state) {
        const { t, lang, canWrite } = this.ctx;
        const list = el("div", { class: "picker-list" });
        for (const rule of state.rules) {
            const sub = describeActions(rule.actions, t, lang) + (rule.enabled ? "" : ` · ${t("ruleOff")}`);
            list.append(el("button", { class: "picker-item", attrs: { type: "button" }, on: { click: () => this._showRule(rule) } }, el("span", { class: "rule-name", text: ruleDisplayName(rule, lang) }), rule.press_count === null ? null : el("span", { class: "count", text: `×${rule.press_count}` }), el("span", { class: "picker-sub", text: sub })));
        }
        const body = el("div", { class: "dialog-body" }, el("p", { class: "hint", text: t("pickerHint") }), list, canWrite
            ? el("div", {}, el("button", {
                class: "primary",
                attrs: { type: "button" },
                text: t("createNew"),
                on: { click: () => this._showRule(null) },
            }))
            : null);
        const footer = el("div", { class: "dialog-footer" }, el("span", { class: "spacer" }), el("button", { attrs: { type: "button" }, text: t("cancel"), on: { click: () => this.close() } }));
        return el("div", {
            class: "dialog",
            attrs: { role: "dialog", "aria-modal": "true", "aria-labelledby": "bh-editor-title" },
        }, this._header(t("pickerTitle", { gesture: gestureLabel(state.gesture, lang) })), body, footer);
    }
    _buildForm(state) {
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
        for (const id of plain?.entityIds ?? [])
            this.selectedTargets.add(id);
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
        selectOptions(mode, MODES, (value) => t(`mode_${value}`), rule?.mode ?? "single");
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
        const builder = el("div", { class: "builder", attrs: { hidden: this.advanced } }, el("div", { class: "field" }, serviceFilter), field("bh-rule-service", t("serviceLabel"), service, serviceError), el("div", { class: "field" }, targetFilter), field("bh-rule-target", t("targetLabel"), target, targetHint), field("bh-rule-data", t("dataLabel"), data, el("div", { class: "hint", text: t("dataHint") }), dataError));
        /* advanced JSON */
        const actionsJson = el("textarea", {
            attrs: { id: "bh-rule-actions-json", rows: "10", spellcheck: "false" },
            props: { value: JSON.stringify(initialActions, null, 2) },
        });
        const actionsError = errorBox();
        const advancedBox = el("div", { class: "advanced-box", attrs: { hidden: !this.advanced } }, field("bh-rule-actions-json", t("actionsJsonLabel"), actionsJson, actionsError));
        /* conditions */
        const conditions = el("textarea", {
            attrs: { id: "bh-rule-conditions", rows: "6", spellcheck: "false" },
            props: {
                value: rule && rule.conditions.length > 0 ? JSON.stringify(rule.conditions, null, 2) : "",
            },
        });
        const conditionsError = errorBox();
        const conditionsCount = rule && rule.conditions.length > 0 ? ` (${rule.conditions.length})` : "";
        const conditionsDetails = el("details", { class: "advanced" }, el("summary", { text: t("conditionsSummary") + conditionsCount }), field("bh-rule-conditions", t("conditionsLabel"), conditions, el("div", { class: "hint", text: t("conditionsHint") }), conditionsError));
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
        let deleteButton = null;
        let copyButton = null;
        let simulateButton = null;
        let confirmBar = el("div", { attrs: { hidden: true } });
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
                            confirmBar.querySelector("button")?.focus();
                        }
                        else {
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
            confirmBar = el("div", { class: "confirm-bar", attrs: { role: "alert", hidden: true } }, el("span", { text: t("deleteConfirm", { name: ruleDisplayName(rule, lang) }) }), yes, el("button", {
                attrs: { type: "button" },
                text: t("cancel"),
                on: {
                    click: () => {
                        confirmBar.hidden = true;
                        deleteButton?.focus();
                    },
                },
            }));
            footer.append(deleteButton, copyButton);
        }
        if (!readOnly)
            footer.append(saveButton);
        footer.append(cancelButton);
        if (readOnly) {
            for (const control of [name, pressCount, data, actionsJson, conditions])
                control.readOnly = true;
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
        const pairs = [
            [pressCount, pressCountError],
            [data, dataError],
            [actionsJson, actionsError],
            [conditions, conditionsError],
        ];
        for (const [control, box] of pairs) {
            control.addEventListener("input", () => setFieldError(control, box, null));
        }
        const body = el("div", { class: "dialog-body" }, el("div", { class: "hint", text: `${state.entity.name || state.entity.entity_id} · ${state.entity.entity_id}` }), readOnly ? el("div", { class: "hint", text: t("readOnlyNote") }) : null, field("bh-rule-name", t("fieldName"), name), el("div", { class: "grid" }, field("bh-rule-gesture", t("fieldGesture"), gesture), field("bh-rule-press-count", t("fieldPressCount"), pressCount, pressCountError)), el("div", { class: "grid" }, field("bh-rule-mode", t("fieldMode"), mode), field("bh-rule-max", t("fieldMaxExceeded"), maxExceeded), field("bh-rule-enabled", t("fieldEnabled"), enabled)), el("fieldset", {}, el("legend", { text: t("actionsLegend") }), el("label", { class: "checkbox" }, advanced, el("span", { text: t("advancedMode") })), builder, advancedBox), conditionsDetails, formError, simResult, confirmBar);
        const form = el("form", {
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
        }, this._header(rule === null ? t("editorNew") : t("editorEdit")), body, footer);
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
    _updatePressCountHint() {
        const refs = this.refs;
        const state = this.state;
        if (refs === null || state === null)
            return;
        const selected = refs.gesture.value;
        const hints = [];
        for (const option of state.entity.gestures) {
            if (option.gesture === selected && option.press_count !== null && !hints.includes(option.press_count)) {
                hints.push(option.press_count);
            }
        }
        hints.sort((a, b) => a - b);
        refs.pressCount.placeholder = hints.length > 0 ? String(hints[0]) : this.ctx.t("pressCountAny");
    }
    _updateSimulateState() {
        const refs = this.refs;
        const state = this.state;
        if (refs === null || state === null || refs.simulateButton === null)
            return;
        const eventType = eventTypeFor(state.entity, refs.gesture.value);
        refs.simulateButton.disabled = this.busy || eventType === null;
        refs.simulateButton.title =
            eventType === null ? this.ctx.t("simulateNoEvent") : this.ctx.t("simulateTitle");
    }
    _fillServices() {
        const refs = this.refs;
        if (refs === null)
            return;
        if (this.selectedService !== "" &&
            !this.services.some((item) => item.value === this.selectedService)) {
            // The rule calls a service this Home Assistant does not know.
            this.services.push({
                value: this.selectedService,
                label: `${this.selectedService} — ${this.ctx.t("unknownService")}`,
                title: "",
                search: this.selectedService,
            });
        }
        fillOptions(refs.service, this.services, refs.serviceFilter.value, new Set([this.selectedService]), this.ctx.t("servicePlaceholder"));
        refs.service.disabled = !this.ctx.canWrite;
    }
    _onServiceChange() {
        const refs = this.refs;
        if (refs === null)
            return;
        const value = refs.service.value;
        if (value === this.selectedService)
            return;
        this.selectedService = value;
        setFieldError(refs.service, refs.serviceError, null);
        this.selectedTargets.clear();
        this.targets = collectEntities(this.ctx.hass, domainOf(value), this.ctx.lang);
        refs.targetFilter.value = "";
        this._fillTargets();
    }
    _fillTargets() {
        const refs = this.refs;
        if (refs === null)
            return;
        const { t, canWrite } = this.ctx;
        const hasService = domainOf(this.selectedService) !== null;
        fillOptions(refs.target, this.targets, refs.targetFilter.value, this.selectedTargets, "");
        refs.target.disabled = !canWrite || !hasService;
        refs.targetFilter.disabled = !canWrite || !hasService;
        refs.targetHint.textContent = hasService
            ? `${t("targetHint")} ${t("targetSelected", { n: this.selectedTargets.size })}`
            : t("targetNone");
    }
    _onTargetChange() {
        const refs = this.refs;
        if (refs === null)
            return;
        this.selectedTargets.clear();
        for (const option of refs.target.selectedOptions)
            this.selectedTargets.add(option.value);
        this._fillTargets();
    }
    _showAdvanced(on) {
        const refs = this.refs;
        if (refs === null)
            return;
        this.advanced = on;
        refs.advanced.checked = on;
        refs.builder.hidden = on;
        refs.advancedBox.hidden = !on;
    }
    _readData() {
        const refs = this.refs;
        if (refs === null)
            return { data: null };
        const text = refs.data.value.trim();
        if (text === "")
            return { data: null };
        const parsed = parseJson(text);
        if (parsed.error !== null)
            return { error: this.ctx.t("errorJson", { error: parsed.error }) };
        if (!isRecord(parsed.value))
            return { error: this.ctx.t("errorDataObject") };
        return { data: parsed.value };
    }
    _builderActions() {
        if (this.selectedService === "")
            return [];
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
    _toggleAdvanced(on) {
        const refs = this.refs;
        if (refs === null)
            return;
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
        for (const id of call?.entityIds ?? [])
            this.selectedTargets.add(id);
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
    _validate() {
        const refs = this.refs;
        const state = this.state;
        if (refs === null || state === null)
            return null;
        const { t } = this.ctx;
        const bad = [];
        const fail = (control, box, message) => {
            setFieldError(control, box, message);
            bad.push(control);
        };
        refs.formError.hidden = true;
        let pressCount = null;
        const raw = refs.pressCount.value.trim();
        if (refs.pressCount.validity.badInput || (raw !== "" && (!/^\d+$/.test(raw) || Number(raw) < 1))) {
            fail(refs.pressCount, refs.pressCountError, t("errorPressCount"));
        }
        else if (raw !== "") {
            pressCount = Number(raw);
        }
        let actions = [];
        if (this.advanced) {
            const parsed = parseJson(refs.actionsJson.value);
            if (parsed.error !== null) {
                fail(refs.actionsJson, refs.actionsError, t("errorJson", { error: parsed.error }));
            }
            else if (!isObjectArray(parsed.value)) {
                fail(refs.actionsJson, refs.actionsError, t("errorActionsArray"));
            }
            else {
                actions = parsed.value;
            }
        }
        else {
            if (this.selectedService === "")
                fail(refs.service, refs.serviceError, t("errorNoService"));
            const read = this._readData();
            if ("error" in read) {
                fail(refs.data, refs.dataError, read.error);
            }
            else {
                actions = [
                    buildServiceCall({
                        action: this.selectedService,
                        entityIds: [...this.selectedTargets],
                        data: read.data,
                    }),
                ];
            }
        }
        let conditions = [];
        const conditionsText = refs.conditions.value.trim();
        if (conditionsText !== "") {
            const parsed = parseJson(conditionsText);
            if (parsed.error !== null) {
                fail(refs.conditions, refs.conditionsError, t("errorJson", { error: parsed.error }));
            }
            else if (!isObjectArray(parsed.value)) {
                fail(refs.conditions, refs.conditionsError, t("errorConditionsArray"));
            }
            else {
                conditions = parsed.value;
            }
        }
        if (bad.length > 0) {
            bad[0]?.focus();
            return null;
        }
        const existing = state.rule;
        const rule = {
            entity_id: state.entity.entity_id,
            gesture: refs.gesture.value,
            press_count: pressCount,
            actions,
            conditions,
            mode: refs.mode.value,
            max_exceeded: refs.maxExceeded.value,
            enabled: refs.enabled.checked,
            name: refs.name.value.trim(),
        };
        if (existing !== null)
            rule.id = existing.id;
        // device_id / entity_unique_id are optional and recomputed by the backend;
        // they are sent only when the edited rule already carries them.
        const deviceId = existing?.device_id ?? null;
        if (deviceId !== null)
            rule.device_id = deviceId;
        const uniqueId = existing?.entity_unique_id ?? null;
        if (uniqueId !== null)
            rule.entity_unique_id = uniqueId;
        return rule;
    }
    _setBusy(busy, kind = "saving") {
        this.busy = busy;
        const refs = this.refs;
        if (refs === null)
            return;
        const { t } = this.ctx;
        refs.saveButton.disabled = busy;
        refs.saveButton.textContent = busy && kind === "saving" ? t("saving") : t("save");
        refs.cancelButton.disabled = busy;
        if (refs.deleteButton !== null) {
            refs.deleteButton.disabled = busy;
            refs.deleteButton.textContent = busy && kind === "deleting" ? t("deleting") : t("delete");
        }
        if (refs.copyButton !== null)
            refs.copyButton.disabled = busy;
        this._updateSimulateState();
    }
    _showFormError(message) {
        const refs = this.refs;
        if (refs === null)
            return;
        refs.formError.textContent = message;
        refs.formError.hidden = false;
    }
    async _save() {
        const rule = this._validate();
        if (rule === null)
            return;
        this._setBusy(true, "saving");
        try {
            await this.ctx.api().saveRule(rule);
            await this.ctx.refresh();
            this._setBusy(false);
            this.close();
        }
        catch (error) {
            this._showFormError(this.ctx.t("saveError", { error: errorMessage(error) }));
            this._setBusy(false);
        }
    }
    async _delete() {
        const state = this.state;
        const rule = state?.rule ?? null;
        if (state === null || rule === null)
            return;
        this._setBusy(true, "deleting");
        try {
            await this.ctx.api().deleteRule(rule.id);
            await this.ctx.refresh();
            this._setBusy(false);
            this.close();
        }
        catch (error) {
            this._showFormError(this.ctx.t("deleteError", { error: errorMessage(error) }));
            this._setBusy(false);
        }
    }
    async _simulate() {
        const refs = this.refs;
        const state = this.state;
        if (refs === null || state === null)
            return;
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
            const nodes = [];
            if (result.ignored) {
                nodes.push(el("div", { text: t("simulateIgnored") }));
            }
            else {
                const gesture = result.gesture === null ? "—" : gestureLabel(result.gesture, lang);
                nodes.push(el("div", { text: t("simulateResult", { gesture, n: result.matches.length }) }));
            }
            if (result.matches.length > 0) {
                const list = el("ul");
                for (const match of result.matches) {
                    const conditions = match.conditions_passed === null
                        ? t("simulateCondUnknown")
                        : match.conditions_passed
                            ? t("simulateCondPassed")
                            : t("simulateCondFailed");
                    const parts = [match.name || match.rule_id];
                    if (!match.enabled)
                        parts.push(`(${t("simulateRuleOff")})`);
                    if (match.conflict === true)
                        parts.push(`(${t("conflictBadge")})`);
                    parts.push(`— ${conditions}`);
                    parts.push(`— ${describeActions(match.actions, t, lang)}`);
                    list.append(el("li", { text: parts.join(" ") }));
                }
                nodes.push(list);
            }
            fill(refs.simResult, ...nodes);
            refs.simResult.hidden = false;
        }
        catch (error) {
            refs.simResult.textContent = t("simulateError", { error: errorMessage(error) });
            refs.simResult.hidden = false;
        }
        finally {
            this._setBusy(false);
        }
    }
}

/**
 * Panel CSS (shadow DOM). Colors come from Home Assistant theme variables so
 * the panel follows light and dark themes. No external fonts or images.
 */
const PANEL_STYLES = `
:host {
  display: block;
  box-sizing: border-box;
  color: var(--primary-text-color, #212121);
  font-family: inherit;
  line-height: 1.4;
}
:host([hidden]) {
  display: none;
}
*,
*::before,
*::after {
  box-sizing: inherit;
}
[hidden] {
  display: none !important;
}
h1,
h2,
h3,
p {
  margin: 0;
}
button {
  font: inherit;
  color: var(--primary-color, #03a9f4);
  background: transparent;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 6px;
  padding: 6px 12px;
  cursor: pointer;
  white-space: nowrap;
}
button:hover:not(:disabled) {
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent);
}
button:disabled {
  color: var(--disabled-text-color, #9e9e9e);
  cursor: default;
}
button.primary {
  background: var(--primary-color, #03a9f4);
  border-color: var(--primary-color, #03a9f4);
  color: var(--text-primary-color, #fff);
}
button.primary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 85%, #000);
}
button.danger {
  color: var(--error-color, #db4437);
  border-color: var(--error-color, #db4437);
}
button.danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--error-color, #db4437) 12%, transparent);
}
button.small {
  padding: 2px 8px;
  font-size: 0.85em;
}
button.icon {
  padding: 2px 8px;
  font-size: 1.1rem;
  line-height: 1.2;
  color: var(--secondary-text-color, #727272);
}
:focus-visible {
  outline: 2px solid var(--primary-color, #03a9f4);
  outline-offset: 2px;
}
code {
  font-family: var(--code-font-family, ui-monospace, monospace);
  font-size: 0.9em;
}

.panel {
  max-width: 1600px;
  margin: 0 auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.card {
  background: var(--card-background-color, #fff);
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: var(--ha-card-border-radius, 12px);
  padding: 16px;
  min-width: 0;
}
.section-title {
  font-size: 1.1rem;
  font-weight: 500;
  margin-bottom: 4px;
}
.hint {
  color: var(--secondary-text-color, #727272);
  font-size: 0.88rem;
}
.muted {
  color: var(--secondary-text-color, #727272);
}
.num {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/* ---- header ---- */
.title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}
.title-row h1 {
  flex: 1 1 auto;
  font-size: 1.5rem;
  font-weight: 500;
  min-width: 0;
}
.stats {
  margin-top: 4px;
  color: var(--secondary-text-color, #727272);
  font-size: 0.95rem;
}
.stat b {
  font-weight: 600;
  color: var(--primary-text-color, #212121);
}
.stat.problem,
.stat.problem b {
  color: var(--error-color, #db4437);
}
.banner {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid currentColor;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
}
.banner.warning {
  color: var(--warning-color, #ffa600);
  background: color-mix(in srgb, var(--warning-color, #ffa600) 14%, transparent);
}
.banner.warning .banner-text {
  color: var(--primary-text-color, #212121);
}
.banner.error {
  color: var(--error-color, #db4437);
  background: color-mix(in srgb, var(--error-color, #db4437) 12%, transparent);
}
.banner.error .banner-text {
  color: var(--primary-text-color, #212121);
  flex: 1 1 240px;
  min-width: 0;
  overflow-wrap: anywhere;
}
.banner-icon {
  flex: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: currentColor;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.banner-icon::after {
  content: "!";
  color: var(--card-background-color, #fff);
  font-size: 0.85rem;
  font-weight: 700;
}

/* ---- live capture ---- */
.last-press {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 10px;
}
.last-press .lp-label {
  font-weight: 500;
}
.last-press .lp-time {
  font-variant-numeric: tabular-nums;
  color: var(--secondary-text-color, #727272);
}
.last-press .lp-id {
  color: var(--secondary-text-color, #727272);
  font-size: 0.82rem;
}
.last-press .lp-arrow {
  color: var(--disabled-text-color, #9e9e9e);
}
.last-press .lp-gesture {
  font-weight: 600;
  color: var(--primary-color, #03a9f4);
}
.last-press .lp-matched {
  color: var(--secondary-text-color, #727272);
}
.last-press.muted .lp-gesture,
.last-press.muted .lp-entity {
  color: var(--disabled-text-color, #9e9e9e);
  font-weight: 400;
}
.capture-note {
  margin-top: 8px;
  color: var(--secondary-text-color, #727272);
  font-size: 0.88rem;
}
.capture-note.error {
  color: var(--error-color, #db4437);
}
.log {
  margin-top: 10px;
}
.log summary {
  cursor: pointer;
  color: var(--primary-color, #03a9f4);
  user-select: none;
}
.log-scroll {
  margin-top: 8px;
  max-height: 320px;
  overflow: auto;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 8px;
}
.log-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}
.log-table th,
.log-table td {
  padding: 4px 8px;
  text-align: left;
  border-bottom: 1px solid var(--divider-color, #e0e0e0);
  vertical-align: top;
}
.log-table thead th {
  position: sticky;
  top: 0;
  background: var(--card-background-color, #fff);
  font-weight: 600;
  white-space: nowrap;
}
.log-table tbody tr:last-child td {
  border-bottom: none;
}
.log-table tr.muted td {
  color: var(--disabled-text-color, #9e9e9e);
}
.count {
  margin-left: 4px;
  font-size: 0.75rem;
  color: var(--secondary-text-color, #727272);
  white-space: nowrap;
}

/* ---- matrix ---- */
.matrix-wrap {
  margin-top: 10px;
  overflow-x: auto;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 8px;
}
.matrix {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
}
.matrix th,
.matrix td {
  padding: 8px 10px;
  text-align: left;
  vertical-align: middle;
  border-bottom: 1px solid var(--divider-color, #e0e0e0);
  border-right: 1px solid var(--divider-color, #e0e0e0);
}
.matrix tr > :last-child {
  border-right: none;
}
.matrix tbody tr:last-child > * {
  border-bottom: none;
}
.matrix thead th {
  background: var(--card-background-color, #fff);
  font-weight: 600;
  white-space: nowrap;
}
.matrix .row-head {
  position: sticky;
  left: 0;
  z-index: 1;
  min-width: 220px;
  max-width: 340px;
  background: var(--card-background-color, #fff);
  font-weight: 400;
  overflow-wrap: anywhere;
}
.matrix .row-title {
  font-weight: 500;
}
.matrix .row-sub {
  color: var(--secondary-text-color, #727272);
  font-size: 0.8rem;
}
.matrix .group-row th {
  font-weight: 600;
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, var(--card-background-color, #fff));
}
.matrix .group-row td {
  background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, var(--card-background-color, #fff));
}
.matrix .badges {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}
.matrix .badges:empty {
  display: none;
}
.badge {
  display: inline-flex;
  align-items: center;
  padding: 0 8px;
  border: 1px solid currentColor;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 600;
  white-space: nowrap;
}
.badge.warning {
  color: var(--warning-color, #ffa600);
}
.badge.error {
  color: var(--error-color, #db4437);
}
.badge.muted {
  color: var(--secondary-text-color, #727272);
}
.matrix tr.row-unavailable .row-title {
  color: var(--disabled-text-color, #9e9e9e);
}
.matrix td.cell {
  min-width: 104px;
  text-align: center;
  cursor: pointer;
}
.matrix td.cell[aria-disabled="true"] {
  cursor: default;
}
.matrix td.cell:focus-visible {
  outline-offset: -2px;
}
.matrix td.cell.unsupported {
  background-image: repeating-linear-gradient(
    -45deg,
    var(--divider-color, #e0e0e0) 0,
    var(--divider-color, #e0e0e0) 1px,
    transparent 1px,
    transparent 9px
  );
}
.matrix td.cell.unsupported.has-rule {
  background-color: color-mix(in srgb, var(--warning-color, #ffa600) 10%, transparent);
}
.matrix td.cell.empty:hover,
.matrix td.cell.has-rule:hover {
  background-color: color-mix(in srgb, var(--primary-color, #03a9f4) 10%, transparent);
}
.matrix td.cell .plus {
  color: var(--disabled-text-color, #9e9e9e);
  opacity: 0.45;
  font-size: 1.1rem;
}
.matrix td.cell.empty:hover .plus {
  color: var(--primary-color, #03a9f4);
  opacity: 1;
}
.matrix td.cell .rule-name {
  font-weight: 500;
}
.matrix td.cell.off .rule-name,
.matrix td.cell.off .rule-count {
  color: var(--disabled-text-color, #9e9e9e);
  font-weight: 400;
  text-decoration: line-through;
}
.matrix td.cell.conflict {
  background-color: color-mix(in srgb, var(--error-color, #db4437) 14%, transparent);
  color: var(--error-color, #db4437);
}
.matrix td.cell.conflict .rule-count {
  font-weight: 600;
}
.matrix td.cell.conflict .count {
  color: inherit;
}

@keyframes bh-flash {
  from {
    background-color: color-mix(in srgb, var(--primary-color, #03a9f4) 55%, var(--card-background-color, #fff));
  }
}
@keyframes bh-flash-muted {
  from {
    background-color: color-mix(in srgb, var(--disabled-text-color, #9e9e9e) 45%, var(--card-background-color, #fff));
  }
}
.flash {
  animation: bh-flash 1.5s ease-out;
}
.flash.flash-muted {
  animation-name: bh-flash-muted;
}
.flash-static {
  box-shadow: inset 0 0 0 2px var(--primary-color, #03a9f4);
}
.flash-static.flash-muted {
  box-shadow: inset 0 0 0 2px var(--disabled-text-color, #9e9e9e);
}
@media (prefers-reduced-motion: reduce) {
  .flash,
  .flash.flash-muted {
    animation: none;
  }
}

/* ---- empty state ---- */
.empty {
  padding: 24px 8px;
  text-align: center;
}
.empty h3 {
  font-size: 1.15rem;
  font-weight: 500;
  margin-bottom: 8px;
}
.empty p {
  max-width: 640px;
  margin: 0 auto 6px;
  color: var(--secondary-text-color, #727272);
}

/* ---- problems ---- */
.problem-group + .problem-group {
  margin-top: 16px;
}
.problem-group h3 {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 2px;
}
.problem-list {
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
}
.problem-item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  padding: 8px 0;
  border-top: 1px solid var(--divider-color, #e0e0e0);
}
.problem-text {
  flex: 1 1 240px;
  min-width: 0;
  overflow-wrap: anywhere;
}
.problem-sub {
  color: var(--secondary-text-color, #727272);
  font-size: 0.85rem;
}
.problem-rules {
  list-style: none;
  margin: 4px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.problem-rules li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

/* ---- dialogs ---- */
.overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  overflow: auto;
  padding: 24px 16px;
  background: rgba(0, 0, 0, 0.45);
}
.overlay.second {
  z-index: 1001;
}
.dialog {
  margin: auto;
  width: min(780px, 100%);
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--card-background-color, #fff);
  border-radius: var(--ha-card-border-radius, 12px);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
}
.dialog-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px 20px 8px;
}
.dialog-header h2 {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 1.2rem;
  font-weight: 500;
  overflow-wrap: anywhere;
}
.dialog-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 8px 20px 16px;
}
.dialog-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 12px 20px 16px;
  border-top: 1px solid var(--divider-color, #e0e0e0);
}
.spacer {
  flex: 1 1 auto;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.field > label,
.field-label {
  font-size: 0.85rem;
  color: var(--secondary-text-color, #727272);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
  align-items: end;
}
input[type="text"],
input[type="search"],
input[type="number"],
select,
textarea {
  width: 100%;
  min-width: 0;
  font: inherit;
  color: var(--primary-text-color, #212121);
  background: var(--card-background-color, #fff);
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 6px;
  padding: 6px 8px;
}
select[multiple] {
  min-height: 8.5rem;
}
textarea {
  font-family: var(--code-font-family, ui-monospace, monospace);
  font-size: 0.85rem;
  resize: vertical;
}
input:disabled,
select:disabled,
textarea:disabled {
  color: var(--disabled-text-color, #9e9e9e);
}
[aria-invalid="true"] {
  border-color: var(--error-color, #db4437);
}
.field-error,
.form-error {
  color: var(--error-color, #db4437);
  font-size: 0.85rem;
  overflow-wrap: anywhere;
}
.form-error {
  padding: 8px 10px;
  border: 1px solid var(--error-color, #db4437);
  border-radius: 6px;
  background: color-mix(in srgb, var(--error-color, #db4437) 10%, transparent);
}
.checkbox {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.checkbox input {
  width: 16px;
  height: 16px;
  margin: 0;
  accent-color: var(--primary-color, #03a9f4);
}
fieldset {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
  margin: 0;
  padding: 12px;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 8px;
}
legend {
  padding: 0 6px;
  font-weight: 600;
}
details.advanced > summary {
  cursor: pointer;
  color: var(--primary-color, #03a9f4);
  user-select: none;
}
details.advanced .field {
  margin-top: 8px;
}
.picker-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.picker-item {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 8px;
  text-align: left;
  white-space: normal;
  color: var(--primary-text-color, #212121);
}
.picker-item .picker-sub {
  color: var(--secondary-text-color, #727272);
  font-size: 0.85rem;
}
.confirm-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid var(--error-color, #db4437);
  border-radius: 6px;
  background: color-mix(in srgb, var(--error-color, #db4437) 10%, transparent);
}
.confirm-bar span {
  flex: 1 1 200px;
}
.sim-result {
  padding: 8px 10px;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 6px;
  font-size: 0.88rem;
}
.sim-result ul {
  margin: 6px 0 0;
  padding-left: 20px;
}
.sim-result li {
  overflow-wrap: anywhere;
}
.copy-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 40vh;
  overflow: auto;
  border: 1px solid var(--divider-color, #e0e0e0);
  border-radius: 8px;
  padding: 8px 10px;
}
.copy-item {
  align-items: flex-start;
}
.copy-item .copy-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow-wrap: anywhere;
}
.copy-result {
  padding: 8px 10px;
  border: 1px solid var(--success-color, #43a047);
  border-radius: 6px;
  background: color-mix(in srgb, var(--success-color, #43a047) 10%, transparent);
}
.copy-result ul {
  margin: 6px 0 0;
  padding-left: 20px;
}

@media (max-width: 600px) {
  .panel {
    padding: 8px;
  }
  .card {
    padding: 12px;
  }
  .dialog-body,
  .dialog-header,
  .dialog-footer {
    padding-left: 12px;
    padding-right: 12px;
  }
  .matrix .row-head {
    min-width: 160px;
  }
}
`;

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
const PANEL_TAG = "button-hub-panel";
const CONFIRM_MS = 4000;
/** `HTMLElement` in a browser; an empty class in Node so the module can be imported. */
const BaseElement = typeof HTMLElement !== "undefined" ? HTMLElement : class {
};
class ButtonHubPanel extends BaseElement {
    constructor() {
        super();
        this._hass = null;
        this._panel = null;
        this._connection = null;
        this._unsubscribe = null;
        this._subToken = 0;
        this._loadToken = 0;
        this._snapshot = null;
        this._loading = false;
        this._error = null;
        this._captureError = null;
        this._capture = new CaptureStore();
        this._lang = "en";
        this._t = makeT("en");
        this._canWrite = false;
        this._logOpen = false;
        const root = this.attachShadow({ mode: "open" });
        root.append(el("style", { text: PANEL_STYLES }));
        this._headerEl = el("header", { class: "card" });
        this._captureEl = el("section", { class: "card" });
        this._contentEl = el("section", { class: "card" });
        this._problemsEl = el("section", { class: "card" });
        this._overlayHost = el("div", { class: "overlay-host" });
        root.append(el("div", { class: "panel" }, this._headerEl, this._captureEl, this._contentEl, this._problemsEl), this._overlayHost);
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
    get hass() {
        return this._hass;
    }
    set hass(hass) {
        this._hass = hass;
        if (this.isConnected)
            this._onHassUpdate();
    }
    get panel() {
        return this._panel;
    }
    set panel(panel) {
        this._panel = panel;
    }
    connectedCallback() {
        // The element may have been created before this module was evaluated:
        // then `hass` / `panel` are own properties that hide the accessors.
        this._upgradeProperty("hass");
        this._upgradeProperty("panel");
        if (this._hass !== null)
            this._onHassUpdate();
    }
    disconnectedCallback() {
        this._unsubscribeCapture();
        this._connection = null;
        this._editor.close();
        this._copy.close();
    }
    _upgradeProperty(name) {
        const self = this;
        if (!Object.prototype.hasOwnProperty.call(this, name))
            return;
        const value = self[name];
        delete self[name];
        self[name] = value;
    }
    /**
     * Called on every `set hass`. Only a new WS connection (subscribe + load)
     * or a language / admin change (re-render) does any work.
     */
    _onHassUpdate() {
        const hass = this._hass;
        if (hass === null)
            return;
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
        }
        else if (metaChanged) {
            this._renderAll();
        }
    }
    /* ---- data ---- */
    _createContext() {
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
                if (panel._hass === null)
                    throw new Error("hass is not set");
                return new ButtonHubApi(panel._hass);
            },
            refresh: () => panel._load(),
            findEntity: (entityId) => panel._findEntity(entityId),
            openCopy: (rule) => panel._copy.open(rule),
        };
    }
    async _load() {
        const hass = this._hass;
        if (hass === null)
            return;
        const token = ++this._loadToken;
        this._loading = true;
        this._error = null;
        this._renderHeader();
        this._renderContent();
        try {
            const snapshot = await new ButtonHubApi(hass).fetchSnapshot();
            if (token === this._loadToken)
                this._snapshot = snapshot;
        }
        catch (error) {
            if (token === this._loadToken)
                this._error = errorMessage(error);
        }
        if (token !== this._loadToken)
            return;
        this._loading = false;
        this._renderAll();
    }
    _subscribeCapture() {
        this._unsubscribeCapture();
        const hass = this._hass;
        if (hass === null)
            return;
        const token = ++this._subToken;
        this._captureError = null;
        new ButtonHubApi(hass)
            .subscribeCapture((message) => {
            if (token !== this._subToken)
                return;
            this._capture.handle(message);
        })
            .then((unsubscribe) => {
            if (token !== this._subToken) {
                void Promise.resolve(unsubscribe()).catch(() => undefined);
                return;
            }
            this._unsubscribe = unsubscribe;
        })
            .catch((error) => {
            if (token !== this._subToken)
                return;
            this._captureError = errorMessage(error);
            this._renderCapture();
        });
    }
    _unsubscribeCapture() {
        this._subToken++;
        const unsubscribe = this._unsubscribe;
        this._unsubscribe = null;
        if (unsubscribe === null)
            return;
        try {
            void Promise.resolve(unsubscribe()).catch(() => undefined);
        }
        catch {
            /* the connection is gone already */
        }
    }
    _onCapture(event) {
        this._renderCapture();
        if (event === undefined)
            return;
        flashMatrix(this._contentEl, event.entity_id, event.gesture, event.ignored || event.suppressed);
    }
    _findEntity(entityId) {
        const snapshot = this._snapshot;
        if (snapshot === null)
            return null;
        for (const device of snapshot.switches) {
            for (const entity of device.entities) {
                if (entity.entity_id === entityId)
                    return entity;
            }
        }
        return null;
    }
    _openEditor(entityId, gesture) {
        const entity = this._findEntity(entityId);
        if (entity !== null)
            this._editor.open(entity, gesture);
    }
    async _deleteRule(ruleId) {
        const hass = this._hass;
        if (hass === null)
            return;
        try {
            await new ButtonHubApi(hass).deleteRule(ruleId);
            await this._load();
        }
        catch (error) {
            this._error = this._t("deleteError", { error: errorMessage(error) });
            this._renderHeader();
        }
    }
    /* ---- rendering ---- */
    _renderAll() {
        this._renderHeader();
        this._renderCapture();
        this._renderContent();
        this._renderProblems();
    }
    _renderHeader() {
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
        const nodes = [
            el("div", { class: "title-row" }, el("h1", { text: t("title") }), refresh),
        ];
        if (snapshot !== null) {
            const buttons = snapshot.switches.reduce((sum, device) => sum + device.entities.length, 0);
            const problems = snapshot.orphans.length + snapshot.conflicts.length;
            const stat = (label, count, problem) => el("span", { class: problem ? "stat problem" : "stat" }, `${label}: `, el("b", { text: String(count) }));
            nodes.push(el("div", { class: "stats" }, stat(t("statRemotes"), snapshot.switches.length, false), " · ", stat(t("statButtons"), buttons, false), " · ", stat(t("statRules"), snapshot.rules.length, false), " · ", stat(t("statProblems"), problems, problems > 0)));
            if (snapshot.settings.observer) {
                nodes.push(el("div", { class: "banner warning", attrs: { role: "status" } }, el("span", { class: "banner-icon", attrs: { "aria-hidden": "true" } }), el("span", { class: "banner-text", text: t("observerBanner") })));
            }
        }
        else if (this._error === null) {
            nodes.push(el("div", { class: "hint", text: t("loading") }));
        }
        if (this._error !== null) {
            nodes.push(el("div", { class: "banner error", attrs: { role: "alert" } }, el("span", { class: "banner-icon", attrs: { "aria-hidden": "true" } }), el("span", { class: "banner-text", text: t("loadError", { error: this._error }) }), el("button", {
                attrs: { type: "button" },
                text: t("retry"),
                on: {
                    click: () => {
                        void this._load();
                    },
                },
            })));
        }
        fill(this._headerEl, ...nodes);
    }
    _renderCapture() {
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
    _renderContent() {
        const t = this._t;
        const snapshot = this._snapshot;
        const nodes = [el("h2", { class: "section-title", text: t("matrixTitle") })];
        const buttons = snapshot?.switches.reduce((sum, device) => sum + device.entities.length, 0) ?? 0;
        if (snapshot === null) {
            if (this._error === null)
                nodes.push(el("p", { class: "hint", text: t("loading") }));
        }
        else if (buttons === 0) {
            nodes.push(el("div", { class: "empty" }, el("h3", { text: t("emptyTitle") }), el("p", { text: t("emptyText") }), el("p", { text: t("emptyHint") })));
        }
        else {
            nodes.push(el("p", { class: "hint", text: t("matrixHint") }));
            const wrap = el("div", { class: "matrix-wrap" });
            renderMatrix(wrap, snapshot, { t, lang: this._lang, canWrite: this._canWrite });
            nodes.push(wrap);
        }
        fill(this._contentEl, ...nodes);
    }
    /** Delete button with a second click as confirmation. */
    _deleteButton(ruleId) {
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
                if (button.isConnected)
                    button.disabled = false;
            });
        });
        return button;
    }
    _renderProblems() {
        const snapshot = this._snapshot;
        const t = this._t;
        const lang = this._lang;
        const problems = snapshot === null ? 0 : snapshot.orphans.length + snapshot.conflicts.length;
        this._problemsEl.hidden = problems === 0;
        if (snapshot === null || problems === 0) {
            this._problemsEl.replaceChildren();
            return;
        }
        const nodes = [el("h2", { class: "section-title", text: t("problemsTitle") })];
        if (snapshot.orphans.length > 0) {
            const list = el("ul", { class: "problem-list" });
            for (const rule of snapshot.orphans) {
                const item = el("li", { class: "problem-item" }, el("div", { class: "problem-text" }, el("div", { text: rule.label || ruleDisplayName(rule, lang) }), el("div", {
                    class: "problem-sub",
                    text: `${rule.entity_id} · ${gestureLabel(rule.gesture, lang)}`,
                })));
                if (this._canWrite)
                    item.append(this._deleteButton(rule.id));
                list.append(item);
            }
            nodes.push(el("div", { class: "problem-group" }, el("h3", { text: t("orphansTitle") }), el("p", { class: "hint", text: t("orphansHint") }), list));
        }
        if (snapshot.conflicts.length > 0) {
            const list = el("ul", { class: "problem-list" });
            for (const conflict of snapshot.conflicts) {
                const entity = this._findEntity(conflict.entity_id);
                const rules = el("ul", { class: "problem-rules" });
                for (const ruleId of conflict.rule_ids) {
                    const rule = snapshot.rules.find((candidate) => candidate.id === ruleId);
                    const row = el("li", {}, el("span", { class: "problem-text", text: rule ? rule.label || ruleDisplayName(rule, lang) : ruleId }));
                    if (this._canWrite)
                        row.append(this._deleteButton(ruleId));
                    rules.append(row);
                }
                list.append(el("li", { class: "problem-item" }, el("div", { class: "problem-text" }, el("div", {
                    text: t("conflictItem", {
                        entity: entity === null ? conflict.entity_id : entity.name || conflict.entity_id,
                        gesture: gestureLabel(conflict.gesture, lang),
                        count: conflict.press_count === null ? "" : ` ×${conflict.press_count}`,
                    }),
                }), el("div", { class: "problem-sub", text: conflict.entity_id }), rules)));
            }
            nodes.push(el("div", { class: "problem-group" }, el("h3", { text: t("conflictsTitle") }), el("p", { class: "hint", text: t("conflictsHint") }), list));
        }
        fill(this._problemsEl, ...nodes);
    }
    /* ---- dialogs: Escape closes the top one, Tab stays inside it ---- */
    _onOverlayKeydown(event) {
        const top = this._copy.isOpen ? this._copy.element : this._editor.element;
        if (top === null)
            return;
        if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            if (this._copy.isOpen)
                this._copy.close();
            else
                this._editor.close();
            return;
        }
        if (event.key !== "Tab")
            return;
        const focusables = focusableElements(top);
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (first === undefined || last === undefined)
            return;
        const active = top.getRootNode().activeElement;
        const inside = active !== null && top.contains(active);
        if (event.shiftKey && (active === first || !inside)) {
            event.preventDefault();
            last.focus();
        }
        else if (!event.shiftKey && (active === last || !inside)) {
            event.preventDefault();
            first.focus();
        }
    }
}
/** Registers `<button-hub-panel>`; a no-op outside a browser. */
function defineButtonHubPanel() {
    if (typeof customElements === "undefined" || typeof HTMLElement === "undefined")
        return;
    if (customElements.get(PANEL_TAG) !== undefined)
        return;
    customElements.define(PANEL_TAG, ButtonHubPanel);
}
defineButtonHubPanel();

export { ButtonHubPanel, PANEL_TAG, defineButtonHubPanel };
