/**
 * All UI text. The language comes from `hass.language`; anything unknown falls
 * back to English.
 */

export type Lang = "en" | "ru";

export type Params = Record<string, string | number>;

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
  yamlTitle:
    "A YAML automation already triggers this device. Check that actions do not run twice.",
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
  emptyText:
    "The hub works with event entities whose device class is button (ZHA, Zigbee2MQTT, MQTT). None were found.",
  emptyHint:
    "Add a remote, wait until it shows up in Home Assistant, then press “Refresh”.",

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
  conditionsHint:
    'Empty — no conditions. For example: [{"condition": "state", "entity_id": "binary_sensor.night", "state": "on"}]',
  errorJson: "Invalid JSON: {error}",
  errorDataObject: "Data must be a JSON object.",
  errorActionsArray: "Actions must be an array of JSON objects.",
  errorConditionsArray: "Conditions must be an array of JSON objects.",
  errorNoService: "Select a service.",
  errorPressCount: "The press count must be a whole number of at least 1.",
  errorAdvancedNotPlain:
    "The JSON is not exactly one service call. Keep advanced mode or fix the JSON.",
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
  copyNone:
    "No other remote has a button “{label}” that supports the “{gesture}” gesture.",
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

export type StringKey = keyof typeof en;

const ru: Record<StringKey, string> = {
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
  yamlTitle:
    "Для этого устройства уже есть YAML-автоматизация. Проверьте, не выполняются ли действия дважды.",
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
  emptyText:
    "Центр работает с сущностями event с device class button (ZHA, Zigbee2MQTT, MQTT). Таких сущностей сейчас нет.",
  emptyHint:
    "Добавьте пульт, дождитесь, пока он появится в Home Assistant, и нажмите «Обновить».",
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
  conditionsHint:
    "Пусто — без условий. Например: [{\"condition\": \"state\", \"entity_id\": \"binary_sensor.night\", \"state\": \"on\"}]",
  errorJson: "Некорректный JSON: {error}",
  errorDataObject: "Данные должны быть JSON-объектом.",
  errorActionsArray: "Действия должны быть массивом JSON-объектов.",
  errorConditionsArray: "Условия должны быть массивом JSON-объектов.",
  errorNoService: "Выберите службу.",
  errorPressCount: "Количество нажатий должно быть целым числом не меньше 1.",
  errorAdvancedNotPlain:
    "В JSON не ровно один вызов службы. Оставьте расширенный режим или исправьте JSON.",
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

function isKey(value: string): value is StringKey {
  return Object.prototype.hasOwnProperty.call(en, value);
}

export function pickLang(language: string | null | undefined): Lang {
  const base = (language ?? "").split("-")[0]?.toLowerCase();
  return base === "ru" ? "ru" : "en";
}

export type TFunction = (key: StringKey, params?: Params) => string;

export function makeT(lang: Lang): TFunction {
  const dict: Record<StringKey, string> = lang === "ru" ? ru : en;
  return (key, params) => {
    let text: string = dict[key] ?? en[key] ?? key;
    if (params) {
      for (const [name, value] of Object.entries(params)) {
        text = text.replaceAll(`{${name}}`, String(value));
      }
    }
    return text;
  };
}

export type PluralForms = readonly [string, string, string];

/** Russian has three plural forms; English reuses the third one as "many". */
export function plural(lang: Lang, count: number, forms: PluralForms): string {
  if (lang !== "ru") return count === 1 ? forms[0] : forms[2];
  const abs = Math.abs(count) % 100;
  const last = abs % 10;
  if (abs > 10 && abs < 20) return forms[2];
  if (last > 1 && last < 5) return forms[1];
  if (last === 1) return forms[0];
  return forms[2];
}

function splitForms(value: string): PluralForms {
  const [one, few, many] = value.split("|");
  return [one ?? value, few ?? value, many ?? value];
}

export function rulesWord(lang: Lang, count: number): string {
  return plural(lang, count, splitForms(lang === "ru" ? ru.rulesForms : en.rulesForms));
}

export function stepsWord(lang: Lang, count: number): string {
  return plural(lang, count, splitForms(lang === "ru" ? ru.stepsForms : en.stepsForms));
}

/** Canonical gestures get a localized name; `raw:*` keeps its token. */
export function gestureLabel(gesture: string, lang: Lang): string {
  const key = `gesture_${gesture}`;
  if (isKey(key)) return lang === "ru" ? ru[key] : en[key];
  return gesture;
}

/** Server token of a `skipped` item -> text. */
export function reasonText(reason: string, t: TFunction): string {
  const key = `reason_${reason}`;
  return isKey(key) ? t(key) : t("reason_unknown", { reason });
}
