/**
 * Panel CSS (shadow DOM). Colors come from Home Assistant theme variables so
 * the panel follows light and dark themes. No external fonts or images.
 */
export const PANEL_STYLES = `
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
