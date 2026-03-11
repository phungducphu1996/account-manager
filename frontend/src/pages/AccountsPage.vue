<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue';

import {
  assignProxy,
  assignUser,
  bulkAssign,
  bulkAssignProxy,
  bulkStatus,
  createAccount,
  createProxy,
  fetchAccount,
  fetchAccounts,
  fetchProxies,
  fetchStatusOptions,
  fetchUsers,
  importAccountsCsv,
  patchAccount,
} from '@/api/endpoints';
import { useAuthStore } from '@/stores/auth';
import type { Account, AccountImportResponse, ProxyItem, StatusOption, User } from '@/types';

const auth = useAuthStore();

type ColumnKey =
  | 'mail'
  | 'pass'
  | 'assigned_username'
  | 'status'
  | 'city_login'
  | 'link_url'
  | 'updated_at'
  | 'actions'
  | 'account_type'
  | 'proxy'
  | 'two_fa'
  | 'note';

type GridPreset = 'operations' | 'triage' | 'security' | 'full';

interface ColumnSetting {
  key: ColumnKey;
  title: string;
  visible: boolean;
  width: number;
  minWidth: number;
  maxWidth: number;
  sortable?: boolean;
}

type ImportFieldKey =
  | 'mail'
  | 'pass'
  | 'status'
  | 'assigned_user'
  | 'city_login'
  | 'two_fa'
  | 'note'
  | 'link_url'
  | 'account_type';

interface ImportFieldDefinition {
  key: ImportFieldKey;
  label: string;
  required?: boolean;
  hint?: string;
}

interface ImportPreviewRow {
  row_index: number;
  mail: string;
  pass: string;
  status: string;
  assigned_user: string;
  city_login: string;
  two_fa: string;
  note: string;
  link_url: string;
}

const baseColumns: ColumnSetting[] = [
  { key: 'mail', title: 'Mail', visible: true, width: 300, minWidth: 220, maxWidth: 520 },
  { key: 'assigned_username', title: 'Assigned User', visible: true, width: 180, minWidth: 130, maxWidth: 320 },
  { key: 'status', title: 'Status', visible: true, width: 150, minWidth: 130, maxWidth: 250 },
  { key: 'city_login', title: 'City', visible: true, width: 130, minWidth: 100, maxWidth: 240 },
  { key: 'link_url', title: 'Link URL', visible: false, width: 280, minWidth: 180, maxWidth: 520 },
  { key: 'updated_at', title: 'Updated', visible: true, width: 180, minWidth: 150, maxWidth: 300 },
  { key: 'actions', title: 'Actions', visible: true, width: 84, minWidth: 72, maxWidth: 120, sortable: false },

  { key: 'pass', title: 'Pass', visible: false, width: 120, minWidth: 100, maxWidth: 220 },
  { key: 'account_type', title: 'Account Type', visible: false, width: 160, minWidth: 130, maxWidth: 280 },
  { key: 'proxy', title: 'Proxy', visible: false, width: 180, minWidth: 140, maxWidth: 320 },
  { key: 'two_fa', title: '2FA', visible: false, width: 120, minWidth: 100, maxWidth: 220 },
  { key: 'note', title: 'Note', visible: false, width: 220, minWidth: 140, maxWidth: 420 },
];

const PRESET_LAYOUTS: Record<GridPreset, { order: ColumnKey[]; visible: ColumnKey[] }> = {
  operations: {
    order: ['mail', 'assigned_username', 'status', 'city_login', 'updated_at', 'actions', 'link_url', 'pass', 'account_type', 'proxy', 'two_fa', 'note'],
    visible: ['mail', 'assigned_username', 'status', 'city_login', 'updated_at', 'actions'],
  },
  triage: {
    order: ['status', 'assigned_username', 'mail', 'city_login', 'updated_at', 'actions', 'link_url', 'pass', 'account_type', 'proxy', 'two_fa', 'note'],
    visible: ['status', 'assigned_username', 'mail', 'city_login', 'updated_at', 'actions'],
  },
  security: {
    order: ['mail', 'pass', 'status', 'two_fa', 'city_login', 'updated_at', 'actions', 'link_url', 'assigned_username', 'account_type', 'proxy', 'note'],
    visible: ['mail', 'pass', 'status', 'two_fa', 'city_login', 'updated_at', 'actions'],
  },
  full: {
    order: ['mail', 'pass', 'assigned_username', 'status', 'city_login', 'link_url', 'account_type', 'proxy', 'two_fa', 'note', 'updated_at', 'actions'],
    visible: ['mail', 'pass', 'assigned_username', 'status', 'city_login', 'link_url', 'account_type', 'proxy', 'two_fa', 'note', 'updated_at', 'actions'],
  },
};

const IMPORT_FIELD_DEFINITIONS: ImportFieldDefinition[] = [
  { key: 'mail', label: 'Mail', required: true },
  { key: 'pass', label: 'Pass', required: true },
  { key: 'status', label: 'Status' },
  { key: 'assigned_user', label: 'Users' },
  { key: 'city_login', label: 'City Login', hint: 'Map from Note' },
  { key: 'two_fa', label: '2FA', hint: 'Map from Note 2' },
  { key: 'note', label: 'Note', hint: 'Map from Ghi chu' },
  { key: 'link_url', label: 'Link URL' },
  { key: 'account_type', label: 'Account Type' },
];

const IMPORT_HEADER_HINTS: Record<ImportFieldKey, string[]> = {
  mail: ['mail', 'email', 'e-mail'],
  pass: ['pass', 'password', 'matkhau', 'mat khau'],
  status: ['status', 'state', 'trangthai', 'trang thai'],
  assigned_user: ['users', 'user', 'owner', 'nguoi', 'nhan su'],
  city_login: ['note', 'note1', 'note 1', 'city', 'city login'],
  two_fa: ['note2', 'note 2', '2fa', 'twofa', 'otp'],
  note: ['ghi chu', 'ghichu', 'note3', 'comment'],
  link_url: ['link', 'url', 'link url', 'shop link'],
  account_type: ['type', 'account type', 'loai', 'accounttype'],
};

const FIXED_USER_ALIAS_ROWS = [
  { source: 'Khỉ', target: 'teamkhi' },
  { source: 'Đức', target: 'teamduc' },
  { source: 'Thảo', target: 'teamthao' },
  { source: 'Luna', target: 'luna' },
];

function cloneColumns(columns: ColumnSetting[]): ColumnSetting[] {
  return columns.map((column) => ({ ...column }));
}

function buildColumnsFromPreset(preset: GridPreset, source: ColumnSetting[] = baseColumns): ColumnSetting[] {
  const byKey = new Map(source.map((column) => [column.key, column]));
  const { order, visible } = PRESET_LAYOUTS[preset];
  const visibleSet = new Set(visible);

  const ordered: ColumnSetting[] = [];
  for (const key of order) {
    const current = byKey.get(key);
    if (!current) {
      continue;
    }
    ordered.push({ ...current, visible: visibleSet.has(key) });
  }

  for (const column of source) {
    if (!ordered.some((entry) => entry.key === column.key)) {
      ordered.push({ ...column, visible: visibleSet.has(column.key) });
    }
  }

  return ordered;
}

function sanitizeColumnOrder(saved: Array<Pick<ColumnSetting, 'key' | 'visible' | 'width'>>): ColumnSetting[] {
  const defaults = new Map(baseColumns.map((column) => [column.key, column]));
  const result: ColumnSetting[] = [];
  const used = new Set<ColumnKey>();

  for (const item of saved) {
    const base = defaults.get(item.key);
    if (!base || used.has(base.key)) {
      continue;
    }

    const width = Number.isFinite(item.width)
      ? Math.max(base.minWidth, Math.min(base.maxWidth, Math.round(Number(item.width))))
      : base.width;

    result.push({
      ...base,
      visible: typeof item.visible === 'boolean' ? item.visible : base.visible,
      width,
    });
    used.add(base.key);
  }

  for (const base of baseColumns) {
    if (!used.has(base.key)) {
      result.push({ ...base });
    }
  }

  if (!result.some((column) => column.visible)) {
    result[0].visible = true;
  }

  return result;
}

const loading = ref(false);
const accounts = ref<Account[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);

const userFilter = ref<string | undefined>(undefined);
const statusFilter = ref<number | undefined>(undefined);
const typeFilter = ref<string>('');
const hideDead = ref(true);
const search = ref('');

const users = ref<User[]>([]);
const proxies = ref<ProxyItem[]>([]);
const statuses = ref<StatusOption[]>([]);

const selectedIds = ref<number[]>([]);
const bulkStatusId = ref<number | null>(null);
const bulkUserId = ref<string | null>(null);
const bulkProxyId = ref<number | null>(null);
const bulkLoading = ref(false);

const rowStatusSaving = reactive<Record<number, boolean>>({});

const drawerOpen = ref(false);
const drawerLoading = ref(false);
const drawerSaving = ref(false);
const drawerError = ref('');
const detailAccount = ref<Account | null>(null);
const proxyMode = ref<'library' | 'manual'>('library');

const detailForm = reactive({
  mail: '',
  pass: '',
  account_type: '',
  link_url: '',
  assigned_user_id: '' as string | '',
  status_id: 0,
  city_login: '',
  two_fa: '',
  note: '',
  proxy_id: null as number | null,
});

const manualProxyForm = reactive({
  provider: '',
  host: '',
  port: 0,
  username: '',
  password: '',
  city: '',
  note: '',
});

const quickCreateOpen = ref(false);
const createMode = ref<'single' | 'bulk'>('single');
const creating = ref(false);
const singleCreate = ref({
  mail: '',
  pass: '',
  account_type: '',
  city_login: '',
  note: '',
  two_fa: '',
  status_id: 0,
  assigned_user_id: '' as string | '',
  proxy_id: null as number | null,
  auto_assign_proxy: false,
});
const bulkCreate = ref({
  text: '',
  status_id: 0,
  assigned_user_id: '' as string | '',
  auto_assign_proxy: false,
});

const importOpen = ref(false);
const importStep = ref(1);
const importLoading = ref(false);
const importFileName = ref('');
const importHeaders = ref<string[]>([]);
const importRows = ref<Array<Record<string, string>>>([]);
const importResult = ref<AccountImportResponse | null>(null);

const importMapping = reactive<Record<ImportFieldKey, string>>({
  mail: '',
  pass: '',
  status: '',
  assigned_user: '',
  city_login: '',
  two_fa: '',
  note: '',
  link_url: '',
  account_type: '',
});

const importDefaults = reactive({
  fallback_status_id: null as number | null,
  fallback_account_type: '',
  auto_assign_proxy: false,
});

const filterAutoReloadLock = ref(false);
let searchDebounceTimer: number | null = null;

const toast = reactive({
  show: false,
  text: '',
  color: 'success',
});

const columnSettings = ref<ColumnSetting[]>(buildColumnsFromPreset('operations'));
const activePreset = ref<GridPreset | 'custom'>('operations');
const dragColumnKey = ref<ColumnKey | null>(null);

const columnStorageKey = computed(() => `accounts_grid_columns_v5_${auth.user?.id ?? 'anon'}`);

const visibleColumns = computed(() => columnSettings.value.filter((column) => column.visible));

const tableHeaders = computed(() =>
  visibleColumns.value.map((column) => ({
    title: column.title,
    key: column.key,
    sortable: column.sortable ?? true,
    width: `${column.width}px`,
  })),
);

const visibleColumnCount = computed(() => columnSettings.value.filter((column) => column.visible).length);

const accountTypes = computed(() => {
  const set = new Set<string>();
  for (const account of accounts.value) {
    if (account.account_type) {
      set.add(account.account_type);
    }
  }
  if (detailAccount.value?.account_type) {
    set.add(detailAccount.value.account_type);
  }
  if (detailForm.account_type) {
    set.add(detailForm.account_type);
  }
  return Array.from(set.values());
});

const statusItems = computed(() =>
  statuses.value.map((status) => ({
    title: status.label,
    value: status.id,
    color: status.color || 'grey',
    key: status.key,
  })),
);

const canBulkAssign = computed(() => auth.isAdmin);

const importHeaderItems = computed(() =>
  importHeaders.value.map((header) => ({
    title: header,
    value: header,
  })),
);

const importOptionalHeaderItems = computed(() => [{ title: 'Ignore', value: '' }, ...importHeaderItems.value]);

const importPreviewRows = computed<ImportPreviewRow[]>(() => {
  return importRows.value.slice(0, 20).map((row, index) => ({
    row_index: index + 1,
    mail: getMappedCell(row, 'mail'),
    pass: getMappedCell(row, 'pass'),
    status: getMappedCell(row, 'status'),
    assigned_user: getMappedCell(row, 'assigned_user'),
    city_login: getMappedCell(row, 'city_login'),
    two_fa: getMappedCell(row, 'two_fa'),
    note: getMappedCell(row, 'note'),
    link_url: getMappedCell(row, 'link_url'),
  }));
});

const importMissingRequiredCount = computed(() => {
  return importRows.value.reduce((count, row) => {
    const mail = getMappedCell(row, 'mail');
    const pass = getMappedCell(row, 'pass');
    if (!mail || !pass) {
      return count + 1;
    }
    return count;
  }, 0);
});

const importUnknownUserValues = computed(() => {
  const unknown = new Set<string>();
  for (const row of importRows.value) {
    const rawUser = getMappedCell(row, 'assigned_user');
    if (!rawUser) {
      continue;
    }
    const normalized = normalizeLookupText(rawUser);
    if (!normalized) {
      continue;
    }
    if (!['khi', 'duc', 'thao', 'luna'].includes(normalized)) {
      unknown.add(rawUser);
    }
  }
  return Array.from(unknown.values()).slice(0, 20);
});

function getColumnSetting(key: ColumnKey): ColumnSetting | undefined {
  return columnSettings.value.find((column) => column.key === key);
}

function getColumnHeaderStyle(key: ColumnKey): Record<string, string> {
  const setting = getColumnSetting(key);
  if (!setting) {
    return {};
  }
  return {
    width: `${setting.width}px`,
    minWidth: `${setting.minWidth}px`,
  };
}

function getColumnCellStyle(key: ColumnKey): Record<string, string> {
  return getColumnHeaderStyle(key);
}

function getStatusColor(statusId: number | null | undefined): string {
  if (!statusId) {
    return '#64748b';
  }
  const color = statusItems.value.find((item) => item.value === statusId)?.color;
  return color || '#64748b';
}

function getStatusLabel(statusId: number | null | undefined): string {
  if (!statusId) {
    return '-';
  }
  return statusItems.value.find((item) => item.value === statusId)?.title ?? '-';
}

function getStatusChipStyle(statusId: number | null | undefined): Record<string, string> {
  const bg = getStatusColor(statusId);
  return {
    backgroundColor: bg,
    color: '#ffffff',
  };
}

function getAccountLinkUrl(account: Account): string {
  if (!account.info_acc || typeof account.info_acc !== 'object') {
    return '';
  }
  const raw = (account.info_acc as Record<string, unknown>).link_url;
  return typeof raw === 'string' ? raw : '';
}

function getUserChipColor(username: string | null | undefined): string {
  if (!username) {
    return 'grey';
  }
  const palette = ['cyan', 'indigo', 'teal', 'blue', 'green', 'deep-orange', 'amber', 'pink'];
  let hash = 0;
  for (let i = 0; i < username.length; i += 1) {
    hash = (hash << 5) - hash + username.charCodeAt(i);
    hash |= 0;
  }
  return palette[Math.abs(hash) % palette.length];
}

function showToast(text: string, color = 'success') {
  toast.text = text;
  toast.color = color;
  toast.show = true;
}

function normalizeLookupText(value: string): string {
  return value
    .replaceAll('Đ', 'D')
    .replaceAll('đ', 'd')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase();
}

function normalizeHeaderName(value: string): string {
  return normalizeLookupText(value)
    .replace(/[^a-z0-9]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function getMappedCell(row: Record<string, string>, field: ImportFieldKey): string {
  const header = importMapping[field];
  if (!header) {
    return '';
  }
  return (row[header] ?? '').trim();
}

function parseCsvText(content: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = '';
  let inQuotes = false;

  const text = content.replace(/^\uFEFF/, '');
  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];

    if (char === '"') {
      if (inQuotes && text[i + 1] === '"') {
        field += '"';
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
      continue;
    }

    if (char === ',' && !inQuotes) {
      row.push(field);
      field = '';
      continue;
    }

    if ((char === '\n' || char === '\r') && !inQuotes) {
      if (char === '\r' && text[i + 1] === '\n') {
        i += 1;
      }
      row.push(field);
      rows.push(row);
      row = [];
      field = '';
      continue;
    }

    field += char;
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }

  return rows.filter((entry) => entry.some((value) => value.trim().length > 0));
}

function autoMapImportColumns() {
  for (const field of IMPORT_FIELD_DEFINITIONS) {
    importMapping[field.key] = '';
  }

  const normalizedHeaders = importHeaders.value.map((header) => ({
    header,
    normalized: normalizeHeaderName(header),
  }));

  for (const field of IMPORT_FIELD_DEFINITIONS) {
    const hints = IMPORT_HEADER_HINTS[field.key];
    let matched = normalizedHeaders.find((entry) => hints.includes(entry.normalized));

    if (!matched) {
      matched = normalizedHeaders.find((entry) => hints.some((hint) => entry.normalized.includes(hint)));
    }

    if (matched) {
      importMapping[field.key] = matched.header;
    }
  }
}

function resetImportWizard() {
  importStep.value = 1;
  importLoading.value = false;
  importFileName.value = '';
  importHeaders.value = [];
  importRows.value = [];
  importResult.value = null;
  for (const field of IMPORT_FIELD_DEFINITIONS) {
    importMapping[field.key] = '';
  }
  importDefaults.fallback_status_id = statuses.value[0]?.id ?? null;
  importDefaults.fallback_account_type = '';
  importDefaults.auto_assign_proxy = false;
}

function openImportWizard() {
  resetImportWizard();
  importOpen.value = true;
}

async function onCsvFileSelected(file: File | File[] | null) {
  const target = Array.isArray(file) ? file[0] : file;
  if (!target) {
    return;
  }

  const content = await target.text();
  const matrix = parseCsvText(content);
  if (matrix.length < 2) {
    showToast('CSV must include header and at least one data row', 'error');
    return;
  }

  const headers = matrix[0].map((value) => value.trim());
  const bodyRows: Array<Record<string, string>> = [];

  for (let i = 1; i < matrix.length; i += 1) {
    const rowValues = matrix[i];
    const rowObject: Record<string, string> = {};
    for (let j = 0; j < headers.length; j += 1) {
      rowObject[headers[j]] = (rowValues[j] ?? '').trim();
    }

    const hasAnyValue = Object.values(rowObject).some((value) => value.length > 0);
    if (hasAnyValue) {
      bodyRows.push(rowObject);
    }
  }

  importFileName.value = target.name;
  importHeaders.value = headers;
  importRows.value = bodyRows;
  importResult.value = null;
  autoMapImportColumns();
  showToast(`Loaded ${bodyRows.length} rows from ${target.name}`);
}

function nextImportStep() {
  if (importStep.value === 1) {
    if (!importRows.value.length) {
      showToast('Please upload CSV file first', 'error');
      return;
    }
    importStep.value = 2;
    return;
  }

  if (importStep.value === 2) {
    if (!importMapping.mail || !importMapping.pass) {
      showToast('Mail and Pass mappings are required', 'error');
      return;
    }
    importStep.value = 3;
  }
}

function prevImportStep() {
  importStep.value = Math.max(1, importStep.value - 1);
}

function humanImportReason(code: string): string {
  const labels: Record<string, string> = {
    created: 'Created',
    mail_exists: 'Mail already exists',
    missing_mail: 'Missing mail',
    missing_pass: 'Missing pass',
    invalid_status: 'Invalid status',
    unknown_user_unassigned: 'User not mapped, left unassigned',
    unexpected_error: 'Unexpected error',
  };
  return labels[code] ?? code;
}

async function runCsvImport() {
  if (!importRows.value.length) {
    showToast('No rows to import', 'error');
    return;
  }

  if (!importMapping.mail || !importMapping.pass) {
    showToast('Mail and Pass mappings are required', 'error');
    return;
  }

  if (!importMapping.status && !importDefaults.fallback_status_id) {
    showToast('Please map Status column or choose fallback status', 'error');
    return;
  }

  importLoading.value = true;
  try {
    const payload = {
      rows: importRows.value,
      mapping: {
        mail: importMapping.mail,
        pass: importMapping.pass,
        status: importMapping.status || null,
        assigned_user: importMapping.assigned_user || null,
        city_login: importMapping.city_login || null,
        two_fa: importMapping.two_fa || null,
        note: importMapping.note || null,
        link_url: importMapping.link_url || null,
        account_type: importMapping.account_type || null,
      },
      defaults: {
        fallback_status_id: importDefaults.fallback_status_id,
        fallback_account_type: importDefaults.fallback_account_type || null,
        auto_assign_proxy: importDefaults.auto_assign_proxy,
      },
    };

    const result = await importAccountsCsv(payload);
    importResult.value = result;
    showToast(`Import done: ${result.created_count} created, ${result.skipped_count} skipped, ${result.error_count} errors`);
    await loadSupportData();
    await loadAccounts();
  } catch {
    showToast('CSV import failed', 'error');
  } finally {
    importLoading.value = false;
  }
}

function isInteractiveElement(target: EventTarget | null): boolean {
  if (!(target instanceof Element)) {
    return false;
  }
  return Boolean(target.closest('a,button,.v-selection-control,.v-field,.v-input,.v-menu'));
}

function rowProps(args: { item: unknown }) {
  const row = (args.item as { raw?: Account })?.raw ?? (args.item as Account);
  const selected = selectedIds.value.includes(row.id);
  return {
    class: selected ? 'accounts-row accounts-row-selected' : 'accounts-row',
  };
}

function onRowClick(event: Event, payload: { item: unknown }) {
  if (isInteractiveElement(event.target)) {
    return;
  }
  const row = (payload.item as { raw?: Account })?.raw ?? (payload.item as Account);
  void openDrawer(row.id);
}

function saveColumnSettings() {
  const payload = columnSettings.value.map((column) => ({
    key: column.key,
    visible: column.visible,
    width: column.width,
  }));
  localStorage.setItem(columnStorageKey.value, JSON.stringify(payload));
}

function loadColumnSettings() {
  const raw = localStorage.getItem(columnStorageKey.value);
  if (!raw) {
    columnSettings.value = buildColumnsFromPreset('operations');
    activePreset.value = 'operations';
    return;
  }

  try {
    const parsed = JSON.parse(raw) as Array<Pick<ColumnSetting, 'key' | 'visible' | 'width'>>;
    columnSettings.value = sanitizeColumnOrder(parsed);
    activePreset.value = 'custom';
  } catch {
    columnSettings.value = buildColumnsFromPreset('operations');
    activePreset.value = 'operations';
  }
}

function applyPreset(preset: GridPreset) {
  columnSettings.value = buildColumnsFromPreset(preset, cloneColumns(columnSettings.value));
  activePreset.value = preset;
}

function setColumnVisibility(key: ColumnKey, visible: boolean) {
  if (!visible && visibleColumnCount.value <= 1) {
    return;
  }
  const column = getColumnSetting(key);
  if (!column) {
    return;
  }
  column.visible = visible;
  activePreset.value = 'custom';
}

function startResize(key: ColumnKey, event: MouseEvent) {
  const column = getColumnSetting(key);
  if (!column) {
    return;
  }
  event.preventDefault();
  event.stopPropagation();

  const startX = event.clientX;
  const startWidth = column.width;

  document.body.style.cursor = 'col-resize';
  document.body.style.userSelect = 'none';

  const onMove = (moveEvent: MouseEvent) => {
    const delta = moveEvent.clientX - startX;
    const nextWidth = startWidth + delta;
    column.width = Math.max(column.minWidth, Math.min(column.maxWidth, Math.round(nextWidth)));
  };

  const onUp = () => {
    document.body.style.cursor = '';
    document.body.style.userSelect = '';
    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('mouseup', onUp);
  };

  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
  activePreset.value = 'custom';
}

function onColumnDragStart(key: ColumnKey, event: DragEvent) {
  dragColumnKey.value = key;
  event.dataTransfer?.setData('text/plain', key);
  event.dataTransfer!.effectAllowed = 'move';
}

function onColumnDrop(targetKey: ColumnKey, event: DragEvent) {
  event.preventDefault();
  const sourceKey = dragColumnKey.value || (event.dataTransfer?.getData('text/plain') as ColumnKey);
  dragColumnKey.value = null;
  if (!sourceKey || sourceKey === targetKey) {
    return;
  }

  const sourceIndex = columnSettings.value.findIndex((column) => column.key === sourceKey);
  const targetIndex = columnSettings.value.findIndex((column) => column.key === targetKey);
  if (sourceIndex < 0 || targetIndex < 0) {
    return;
  }

  const [moved] = columnSettings.value.splice(sourceIndex, 1);
  columnSettings.value.splice(targetIndex, 0, moved);
  activePreset.value = 'custom';
}

function onColumnDragEnd() {
  dragColumnKey.value = null;
}

async function loadSupportData() {
  const statusResp = await fetchStatusOptions(1, 100);
  statuses.value = statusResp.items;

  if (auth.isAdmin) {
    const [userResp, proxyResp] = await Promise.all([fetchUsers(1, 100), fetchProxies(1, 200)]);
    users.value = userResp.items;
    proxies.value = proxyResp.items;
  }

  if (!singleCreate.value.status_id && statuses.value.length) {
    singleCreate.value.status_id = statuses.value[0].id;
    bulkCreate.value.status_id = statuses.value[0].id;
  }
}

async function loadAccounts() {
  loading.value = true;
  try {
    const data = await fetchAccounts({
      page: page.value,
      page_size: pageSize.value,
      user_id: auth.isAdmin ? userFilter.value : undefined,
      status_id: statusFilter.value,
      account_type: typeFilter.value || undefined,
      hide_dead: hideDead.value,
      search: search.value || undefined,
      sort_by: 'updated_at',
      sort_order: 'desc',
    });
    accounts.value = data.items;
    total.value = data.total;
  } finally {
    loading.value = false;
  }
}

function mergeAccount(updated: Account) {
  const idx = accounts.value.findIndex((row) => row.id === updated.id);
  if (idx >= 0) {
    accounts.value[idx] = updated;
  }
}

async function quickStatusChange(account: Account, statusId: number) {
  if (account.status_id === statusId || rowStatusSaving[account.id]) {
    return;
  }
  rowStatusSaving[account.id] = true;
  try {
    const updated = await patchAccount(account.id, { status_id: statusId });
    mergeAccount(updated);
    showToast(`Status updated: ${updated.mail}`);
  } catch {
    showToast('Failed to update status', 'error');
  } finally {
    rowStatusSaving[account.id] = false;
  }
}

function fillDrawerForm(account: Account) {
  detailForm.mail = account.mail;
  detailForm.pass = '';
  detailForm.account_type = account.account_type ?? '';
  detailForm.link_url = getAccountLinkUrl(account);
  detailForm.assigned_user_id = account.assigned_user_id ?? '';
  detailForm.status_id = account.status_id;
  detailForm.city_login = account.city_login ?? '';
  detailForm.two_fa = account.two_fa ?? '';
  detailForm.note = account.note ?? '';
  detailForm.proxy_id = account.proxy_id;
}

function resetManualProxyForm() {
  manualProxyForm.provider = '';
  manualProxyForm.host = '';
  manualProxyForm.port = 0;
  manualProxyForm.username = '';
  manualProxyForm.password = '';
  manualProxyForm.city = '';
  manualProxyForm.note = '';
}

async function openDrawer(accountId: number) {
  drawerOpen.value = true;
  drawerLoading.value = true;
  drawerError.value = '';
  try {
    const account = await fetchAccount(accountId);
    detailAccount.value = account;
    fillDrawerForm(account);
    proxyMode.value = 'library';
    resetManualProxyForm();

    if (auth.isAdmin && !proxies.value.length) {
      const proxyResp = await fetchProxies(1, 200);
      proxies.value = proxyResp.items;
    }
  } finally {
    drawerLoading.value = false;
  }
}

async function saveDrawer() {
  if (!detailAccount.value) {
    return;
  }

  drawerError.value = '';
  drawerSaving.value = true;
  try {
    let nextProxyId = detailForm.proxy_id;
    if (auth.isAdmin && proxyMode.value === 'manual') {
      const port = Number(manualProxyForm.port);
      if (!manualProxyForm.host || !Number.isInteger(port) || port < 1 || port > 65535) {
        drawerError.value = 'Manual proxy requires valid host and port (1-65535).';
        return;
      }
      const createdProxy = await createProxy({
        provider: manualProxyForm.provider || 'manual',
        host: manualProxyForm.host.trim(),
        port,
        username: manualProxyForm.username || null,
        password: manualProxyForm.password || null,
        city: manualProxyForm.city || null,
        note: manualProxyForm.note || null,
        is_active: true,
      });
      nextProxyId = createdProxy.id;
      proxies.value.unshift(createdProxy);
    }

    const payload: {
      status_id: number;
      note: string;
      two_fa: string;
      city_login: string;
      mail?: string;
      pass?: string;
      account_type?: string | null;
      info_acc?: Record<string, unknown> | null;
    } = {
      status_id: detailForm.status_id,
      note: detailForm.note,
      two_fa: detailForm.two_fa,
      city_login: detailForm.city_login,
    };

    if (auth.isAdmin) {
      payload.mail = detailForm.mail.trim();
      payload.account_type = detailForm.account_type || null;
      payload.info_acc = detailForm.link_url.trim() ? { link_url: detailForm.link_url.trim() } : null;
      if (detailForm.pass.trim()) {
        payload.pass = detailForm.pass.trim();
      }
    }

    const updated = await patchAccount(detailAccount.value.id, payload);

    if (auth.isAdmin) {
      await Promise.all([
        assignUser(detailAccount.value.id, detailForm.assigned_user_id || null),
        assignProxy(detailAccount.value.id, nextProxyId ?? null),
      ]);
    }

    const refreshed = await fetchAccount(detailAccount.value.id);
    detailAccount.value = refreshed;
    fillDrawerForm(refreshed);
    mergeAccount(refreshed);
    showToast('Account saved');
  } catch {
    drawerError.value = 'Failed to save account changes.';
  } finally {
    drawerSaving.value = false;
  }
}

async function runBulkStatus() {
  if (!selectedIds.value.length || !bulkStatusId.value) {
    return;
  }
  bulkLoading.value = true;
  try {
    await bulkStatus(selectedIds.value, bulkStatusId.value);
    showToast(`Status updated for ${selectedIds.value.length} accounts`);
    selectedIds.value = [];
    await loadAccounts();
  } catch {
    showToast('Bulk status update failed', 'error');
  } finally {
    bulkLoading.value = false;
  }
}

async function runBulkAssignUser() {
  if (!auth.isAdmin || !selectedIds.value.length) {
    return;
  }
  bulkLoading.value = true;
  try {
    await bulkAssign(selectedIds.value, bulkUserId.value || null);
    showToast(`Assigned user for ${selectedIds.value.length} accounts`);
    selectedIds.value = [];
    await loadAccounts();
  } catch {
    showToast('Bulk user assignment failed', 'error');
  } finally {
    bulkLoading.value = false;
  }
}

async function runBulkAssignProxy() {
  if (!auth.isAdmin || !selectedIds.value.length) {
    return;
  }
  bulkLoading.value = true;
  try {
    await bulkAssignProxy(selectedIds.value, bulkProxyId.value || null);
    showToast(`Assigned proxy for ${selectedIds.value.length} accounts`);
    selectedIds.value = [];
    await loadAccounts();
  } catch {
    showToast('Bulk proxy assignment failed', 'error');
  } finally {
    bulkLoading.value = false;
  }
}

function resetFilters() {
  filterAutoReloadLock.value = true;
  userFilter.value = undefined;
  statusFilter.value = undefined;
  typeFilter.value = '';
  hideDead.value = true;
  search.value = '';
  if (searchDebounceTimer !== null) {
    window.clearTimeout(searchDebounceTimer);
    searchDebounceTimer = null;
  }
  filterAutoReloadLock.value = false;
  if (page.value !== 1) {
    page.value = 1;
    return;
  }
  void loadAccounts();
}

function parseBulkLines(input: string): Array<{ mail: string; pass: string; type: string; city: string; note: string }> {
  return input
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [mail, pass, type = '', city = '', note = ''] = line.split('|').map((chunk) => chunk.trim());
      if (!mail || !pass) {
        throw new Error(`Invalid row format: ${line}`);
      }
      return { mail, pass, type, city, note };
    });
}

async function runQuickCreate() {
  creating.value = true;
  try {
    if (createMode.value === 'single') {
      await createAccount({
        mail: singleCreate.value.mail,
        pass: singleCreate.value.pass,
        account_type: singleCreate.value.account_type || undefined,
        city_login: singleCreate.value.city_login || undefined,
        note: singleCreate.value.note || undefined,
        two_fa: singleCreate.value.two_fa || undefined,
        status_id: singleCreate.value.status_id,
        assigned_user_id: singleCreate.value.assigned_user_id || null,
        proxy_id: singleCreate.value.proxy_id,
        auto_assign_proxy: singleCreate.value.auto_assign_proxy,
      });
    } else {
      const rows = parseBulkLines(bulkCreate.value.text);
      for (const row of rows) {
        await createAccount({
          mail: row.mail,
          pass: row.pass,
          account_type: row.type || undefined,
          city_login: row.city || undefined,
          note: row.note || undefined,
          status_id: bulkCreate.value.status_id,
          assigned_user_id: bulkCreate.value.assigned_user_id || null,
          auto_assign_proxy: bulkCreate.value.auto_assign_proxy,
        });
      }
    }

    showToast('Accounts created');
    quickCreateOpen.value = false;
    singleCreate.value.mail = '';
    singleCreate.value.pass = '';
    singleCreate.value.account_type = '';
    singleCreate.value.city_login = '';
    singleCreate.value.note = '';
    singleCreate.value.two_fa = '';
    bulkCreate.value.text = '';
    await loadAccounts();
  } catch {
    showToast('Create account failed', 'error');
  } finally {
    creating.value = false;
  }
}

async function copyText(value: string | null | undefined) {
  if (!value) {
    return;
  }
  await navigator.clipboard.writeText(value);
  showToast('Copied');
}

watch([page, pageSize], () => {
  void loadAccounts();
});

watch([userFilter, statusFilter, typeFilter, hideDead], () => {
  if (filterAutoReloadLock.value) {
    return;
  }
  if (page.value !== 1) {
    page.value = 1;
    return;
  }
  void loadAccounts();
});

watch(search, () => {
  if (filterAutoReloadLock.value) {
    return;
  }
  if (searchDebounceTimer !== null) {
    window.clearTimeout(searchDebounceTimer);
  }
  searchDebounceTimer = window.setTimeout(() => {
    if (page.value !== 1) {
      page.value = 1;
      return;
    }
    void loadAccounts();
  }, 350);
});

watch(
  columnSettings,
  () => {
    saveColumnSettings();
  },
  { deep: true },
);

watch(columnStorageKey, () => {
  loadColumnSettings();
});

watch(drawerOpen, (opened) => {
  if (!opened) {
    drawerError.value = '';
    detailForm.pass = '';
  }
});

watch(importOpen, (opened) => {
  if (!opened) {
    resetImportWizard();
  }
});

onMounted(async () => {
  loadColumnSettings();
  await loadSupportData();
  await loadAccounts();
});

onBeforeUnmount(() => {
  if (searchDebounceTimer !== null) {
    window.clearTimeout(searchDebounceTimer);
    searchDebounceTimer = null;
  }
  document.body.style.cursor = '';
  document.body.style.userSelect = '';
});
</script>

<template>
  <v-card class="accounts-shell">
    <v-card-title class="d-flex flex-wrap ga-2 align-center">
      <span class="text-h6">Accounts</span>
      <v-spacer />

      <v-menu location="bottom end">
        <template #activator="{ props }">
          <v-btn v-bind="props" variant="outlined" color="secondary" prepend-icon="mdi-view-column-outline">
            Columns
          </v-btn>
        </template>
        <v-card min-width="360">
          <v-card-title class="text-subtitle-1">Column Settings</v-card-title>
          <v-card-text class="pt-0">
            <v-btn-toggle
              :model-value="activePreset"
              density="comfortable"
              variant="outlined"
              class="mb-3"
              @update:model-value="(value) => value && applyPreset(value as GridPreset)"
            >
              <v-btn value="operations">Operations</v-btn>
              <v-btn value="triage">Triage</v-btn>
              <v-btn value="security">Security</v-btn>
              <v-btn value="full">Full</v-btn>
            </v-btn-toggle>

            <div class="column-config-list">
              <div
                v-for="column in columnSettings"
                :key="column.key"
                class="column-config-row"
                draggable="true"
                @dragstart="onColumnDragStart(column.key, $event)"
                @dragover.prevent
                @drop="onColumnDrop(column.key, $event)"
                @dragend="onColumnDragEnd"
              >
                <v-icon size="16" icon="mdi-drag" class="mr-2 text-medium-emphasis" />
                <v-checkbox-btn
                  :model-value="column.visible"
                  :disabled="!column.visible && visibleColumnCount <= 1"
                  @update:model-value="(value) => setColumnVisibility(column.key, Boolean(value))"
                />
                <span class="text-body-2">{{ column.title || 'Actions' }}</span>
                <v-spacer />
                <span class="text-caption text-medium-emphasis">{{ column.width }}px</span>
              </div>
            </div>
          </v-card-text>
        </v-card>
      </v-menu>

      <v-btn v-if="auth.isAdmin" color="secondary" variant="outlined" prepend-icon="mdi-file-import-outline" @click="openImportWizard">
        Import CSV
      </v-btn>
      <v-btn color="primary" prepend-icon="mdi-plus" @click="quickCreateOpen = true">Quick Create</v-btn>
    </v-card-title>

    <v-card-text>
      <v-row dense>
        <v-col cols="12" md="2" v-if="auth.isAdmin">
          <v-select
            v-model="userFilter"
            :items="users"
            item-title="username"
            item-value="id"
            clearable
            label="User"
            density="comfortable"
            variant="outlined"
          />
        </v-col>
        <v-col cols="12" md="2">
          <v-select
            v-model="statusFilter"
            :items="statusItems"
            item-title="title"
            item-value="value"
            clearable
            label="Status"
            density="comfortable"
            variant="outlined"
          />
        </v-col>
        <v-col cols="12" md="2">
          <v-select
            v-model="typeFilter"
            :items="accountTypes"
            clearable
            label="Type"
            density="comfortable"
            variant="outlined"
          />
        </v-col>
        <v-col cols="12" md="3">
          <v-text-field
            v-model="search"
            label="Search mail"
            density="comfortable"
            variant="outlined"
            prepend-inner-icon="mdi-magnify"
          />
        </v-col>
        <v-col cols="12" md="2" class="d-flex align-center">
          <v-switch v-model="hideDead" label="Hide dead" color="primary" inset />
        </v-col>
      </v-row>

      <v-slide-y-transition>
        <v-card v-if="selectedIds.length" class="bulk-bar mt-3" variant="outlined">
          <v-card-text class="d-flex flex-wrap align-center ga-2 py-3">
            <v-chip color="primary" variant="tonal">{{ selectedIds.length }} selected</v-chip>

            <v-select
              v-model="bulkStatusId"
              :items="statusItems"
              item-title="title"
              item-value="value"
              label="Bulk status"
              density="compact"
              variant="outlined"
              hide-details
              style="max-width: 190px"
            />
            <v-btn color="primary" :loading="bulkLoading" @click="runBulkStatus">Apply Status</v-btn>

            <template v-if="canBulkAssign">
              <v-select
                v-model="bulkUserId"
                :items="users"
                item-title="username"
                item-value="id"
                label="Bulk user"
                density="compact"
                variant="outlined"
                clearable
                hide-details
                style="max-width: 190px"
              />
              <v-btn color="secondary" :loading="bulkLoading" @click="runBulkAssignUser">Assign User</v-btn>

              <v-select
                v-model="bulkProxyId"
                :items="proxies"
                item-title="host"
                item-value="id"
                label="Bulk proxy"
                density="compact"
                variant="outlined"
                clearable
                hide-details
                style="max-width: 220px"
              >
                <template #item="{ item, props }">
                  <v-list-item v-bind="props" :title="`${item.raw.host}:${item.raw.port}`" :subtitle="item.raw.provider" />
                </template>
              </v-select>
              <v-btn color="secondary" :loading="bulkLoading" @click="runBulkAssignProxy">Assign Proxy</v-btn>
            </template>
          </v-card-text>
        </v-card>
      </v-slide-y-transition>

      <v-data-table-server
        class="accounts-grid mt-3"
        v-model="selectedIds"
        :headers="tableHeaders"
        :items="accounts"
        item-value="id"
        show-select
        fixed-header
        height="62vh"
        :loading="loading"
        :items-length="total"
        :row-props="rowProps"
        v-model:page="page"
        v-model:items-per-page="pageSize"
        density="comfortable"
        @click:row="onRowClick"
      >
        <template v-for="column in visibleColumns" :key="column.key" #[`header.${column.key}`]>
          <div class="column-header" :style="getColumnHeaderStyle(column.key)">
            <div class="d-flex align-center ga-1 column-header-label">
              <span>{{ column.title }}</span>
            </div>
            <div class="resize-handle" @mousedown="startResize(column.key, $event)" />
          </div>
        </template>

        <template #item.mail="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('mail')">
            <a href="#" @click.prevent="openDrawer(item.id)">{{ item.mail }}</a>
          </div>
        </template>

        <template #item.pass="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('pass')">
            <span>••••••••</span>
          </div>
        </template>

        <template #item.assigned_username="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('assigned_username')">
            <v-chip v-if="item.assigned_username" size="small" variant="tonal" :color="getUserChipColor(item.assigned_username)">
              {{ item.assigned_username }}
            </v-chip>
            <span v-else>-</span>
          </div>
        </template>

        <template #item.status="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('status')">
            <v-progress-circular v-if="rowStatusSaving[item.id]" size="18" width="2" indeterminate color="primary" />
            <v-menu v-else location="bottom start">
              <template #activator="{ props }">
                <v-chip v-bind="props" size="small" variant="flat" :style="getStatusChipStyle(item.status_id)">
                  {{ getStatusLabel(item.status_id) }}
                  <v-icon end icon="mdi-chevron-down" size="14" />
                </v-chip>
              </template>
              <v-list density="compact" min-width="180">
                <v-list-item
                  v-for="status in statusItems"
                  :key="status.value"
                  :title="status.title"
                  @click="quickStatusChange(item, status.value)"
                >
                  <template #prepend>
                    <v-avatar size="10" :style="{ backgroundColor: status.color || '#64748b' }" />
                  </template>
                </v-list-item>
              </v-list>
            </v-menu>
          </div>
        </template>

        <template #item.city_login="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('city_login')">{{ item.city_login || '-' }}</div>
        </template>

        <template #item.link_url="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('link_url')">
            <a v-if="getAccountLinkUrl(item)" :href="getAccountLinkUrl(item)" target="_blank" rel="noopener noreferrer" @click.stop>
              {{ getAccountLinkUrl(item) }}
            </a>
            <span v-else>-</span>
          </div>
        </template>

        <template #item.updated_at="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('updated_at')">{{ new Date(item.updated_at).toLocaleString() }}</div>
        </template>

        <template #item.account_type="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('account_type')">{{ item.account_type || '-' }}</div>
        </template>

        <template #item.proxy="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('proxy')">{{ item.proxy_string || '-' }}</div>
        </template>

        <template #item.two_fa="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('two_fa')">{{ item.two_fa || '-' }}</div>
        </template>

        <template #item.note="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('note')">{{ item.note || '-' }}</div>
        </template>

        <template #item.actions="{ item }">
          <div class="column-cell" :style="getColumnCellStyle('actions')">
            <v-menu location="bottom end">
              <template #activator="{ props }">
                <v-btn v-bind="props" icon="mdi-dots-vertical" variant="text" size="small" />
              </template>
              <v-list density="compact">
                <v-list-item title="Edit account" prepend-icon="mdi-file-document-edit-outline" @click="openDrawer(item.id)" />
                <v-list-item title="Copy mail" prepend-icon="mdi-content-copy" @click="copyText(item.mail)" />
                <v-list-item title="Copy pass" prepend-icon="mdi-lock-outline" @click="copyText(item.pass)" />
                <v-list-item title="Copy link URL" prepend-icon="mdi-link-variant" @click="copyText(getAccountLinkUrl(item))" />
                <v-list-item title="Copy proxy string" prepend-icon="mdi-lan-connect" @click="copyText(item.proxy_string)" />
              </v-list>
            </v-menu>
          </div>
        </template>
      </v-data-table-server>
    </v-card-text>
  </v-card>

  <v-navigation-drawer v-model="drawerOpen" location="right" temporary width="560" class="account-drawer">
    <div class="drawer-shell">
      <div class="drawer-header d-flex align-center ga-2">
        <div>
          <div class="text-subtitle-1 font-weight-medium">Account Detail</div>
          <div class="text-caption text-medium-emphasis">{{ detailAccount?.mail || '-' }}</div>
        </div>
        <v-spacer />
        <v-btn variant="text" icon="mdi-close" @click="drawerOpen = false" />
      </div>

      <div class="drawer-body" v-if="detailAccount">
        <v-alert v-if="drawerError" type="error" variant="tonal" class="mb-3">{{ drawerError }}</v-alert>

        <v-card variant="outlined" class="mb-3">
          <v-card-title class="text-subtitle-2">General</v-card-title>
          <v-card-text>
            <v-row dense>
              <v-col cols="12">
                <v-text-field v-model="detailForm.mail" label="Mail" :readonly="!auth.isAdmin" append-icon="mdi-content-copy" @click:append="copyText(detailForm.mail)" />
              </v-col>
              <v-col cols="12" md="6">
                <v-combobox v-model="detailForm.account_type" :items="accountTypes" label="Account Type" :readonly="!auth.isAdmin" clearable />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="detailForm.link_url"
                  label="Link URL"
                  :readonly="!auth.isAdmin"
                  append-icon="mdi-open-in-new"
                  @click:append="detailForm.link_url && window.open(detailForm.link_url, '_blank')"
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-select
                  v-model="detailForm.assigned_user_id"
                  :items="users"
                  item-title="username"
                  item-value="id"
                  clearable
                  label="Assigned User"
                  :readonly="!auth.isAdmin"
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-select
                  v-model="detailForm.status_id"
                  :items="statusItems"
                  item-title="title"
                  item-value="value"
                  label="Status"
                >
                  <template #selection="{ item: selected }">
                    <v-chip size="small" variant="flat" :style="{ backgroundColor: selected?.raw.color || getStatusColor(detailForm.status_id), color: '#ffffff' }">
                      {{ selected?.title || getStatusLabel(detailForm.status_id) }}
                    </v-chip>
                  </template>
                </v-select>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>

        <v-card variant="outlined" class="mb-3">
          <v-card-title class="text-subtitle-2">Security</v-card-title>
          <v-card-text>
            <v-row dense>
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="detailForm.pass"
                  type="password"
                  :label="auth.isAdmin ? 'New Password (optional)' : 'Password'"
                  :readonly="!auth.isAdmin"
                  :hint="auth.isAdmin ? 'Leave empty to keep current password' : ''"
                  persistent-hint
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="detailForm.two_fa" label="2FA" />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="detailForm.city_login" label="City Login" />
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>

        <v-card variant="outlined" class="mb-3" v-if="auth.isAdmin">
          <v-card-title class="text-subtitle-2 d-flex align-center">
            Proxy
            <v-spacer />
            <v-btn-toggle v-model="proxyMode" mandatory density="comfortable" color="primary">
              <v-btn value="library">Library</v-btn>
              <v-btn value="manual">Manual</v-btn>
            </v-btn-toggle>
          </v-card-title>
          <v-card-text>
            <v-row dense v-if="proxyMode === 'library'">
              <v-col cols="12">
                <v-select
                  v-model="detailForm.proxy_id"
                  :items="proxies"
                  item-title="host"
                  item-value="id"
                  clearable
                  label="Proxy"
                >
                  <template #item="{ item, props }">
                    <v-list-item v-bind="props" :title="`${item.raw.host}:${item.raw.port}`" :subtitle="item.raw.provider" />
                  </template>
                </v-select>
              </v-col>
            </v-row>

            <v-row dense v-else>
              <v-col cols="12" md="4"><v-text-field v-model="manualProxyForm.provider" label="Provider" placeholder="manual" /></v-col>
              <v-col cols="12" md="4"><v-text-field v-model="manualProxyForm.host" label="Host" placeholder="1.2.3.4" /></v-col>
              <v-col cols="12" md="4"><v-text-field v-model="manualProxyForm.port" label="Port" type="number" /></v-col>
              <v-col cols="12" md="6"><v-text-field v-model="manualProxyForm.username" label="Username" /></v-col>
              <v-col cols="12" md="6"><v-text-field v-model="manualProxyForm.password" label="Password" /></v-col>
              <v-col cols="12" md="6"><v-text-field v-model="manualProxyForm.city" label="City" /></v-col>
              <v-col cols="12"><v-textarea v-model="manualProxyForm.note" label="Proxy Note" rows="2" /></v-col>
              <v-col cols="12">
                <v-alert type="info" variant="tonal">Saving will create a new proxy in library and assign it to this account.</v-alert>
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>

        <v-card variant="outlined" class="mb-3">
          <v-card-title class="text-subtitle-2">Activity</v-card-title>
          <v-card-text>
            <v-row dense>
              <v-col cols="12" md="6">
                <v-text-field :model-value="new Date(detailAccount.created_at).toLocaleString()" label="Created" readonly />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field :model-value="new Date(detailAccount.updated_at).toLocaleString()" label="Updated" readonly />
              </v-col>
              <v-col cols="12">
                <v-textarea v-model="detailForm.note" label="Note" rows="4" />
              </v-col>
            </v-row>
          </v-card-text>
        </v-card>
      </div>

      <div class="drawer-footer d-flex align-center ga-2">
        <v-btn variant="text" @click="drawerOpen = false">Close</v-btn>
        <v-spacer />
        <v-btn color="primary" :loading="drawerSaving || drawerLoading" @click="saveDrawer">Save</v-btn>
      </div>
    </div>
  </v-navigation-drawer>

  <v-dialog v-model="importOpen" max-width="1180" scrollable>
    <v-card>
      <v-card-title class="d-flex align-center">
        Import Accounts from CSV
        <v-spacer />
        <v-chip size="small" color="primary" variant="tonal">Step {{ importStep }} / 3</v-chip>
      </v-card-title>

      <v-card-text>
        <div class="d-flex flex-wrap ga-2 mb-4">
          <v-chip :variant="importStep === 1 ? 'flat' : 'tonal'" :color="importStep === 1 ? 'primary' : 'default'">1. Upload</v-chip>
          <v-chip :variant="importStep === 2 ? 'flat' : 'tonal'" :color="importStep === 2 ? 'primary' : 'default'">2. Map Columns</v-chip>
          <v-chip :variant="importStep === 3 ? 'flat' : 'tonal'" :color="importStep === 3 ? 'primary' : 'default'">3. Preview & Import</v-chip>
        </div>

        <div v-if="importStep === 1">
          <v-file-input
            accept=".csv,text/csv"
            label="CSV file"
            prepend-icon="mdi-file-delimited-outline"
            show-size
            chips
            @update:model-value="onCsvFileSelected"
          />

          <v-alert v-if="importRows.length" type="info" variant="tonal" class="mt-3">
            Loaded file: <strong>{{ importFileName }}</strong> | Headers: {{ importHeaders.length }} | Rows: {{ importRows.length }}
          </v-alert>
        </div>

        <div v-else-if="importStep === 2">
          <v-row dense>
            <v-col cols="12" md="7">
              <v-card variant="outlined">
                <v-card-title class="text-subtitle-2">Column Mapping</v-card-title>
                <v-card-text>
                  <v-row dense>
                    <v-col
                      v-for="field in IMPORT_FIELD_DEFINITIONS"
                      :key="field.key"
                      cols="12"
                      md="6"
                    >
                      <v-select
                        v-model="importMapping[field.key]"
                        :items="field.required ? importHeaderItems : importOptionalHeaderItems"
                        item-title="title"
                        item-value="value"
                        :label="field.required ? `${field.label} *` : field.label"
                        :hint="field.hint"
                        persistent-hint
                        density="comfortable"
                        variant="outlined"
                        clearable
                      />
                    </v-col>
                  </v-row>
                </v-card-text>
              </v-card>
            </v-col>

            <v-col cols="12" md="5">
              <v-card variant="outlined" class="mb-3">
                <v-card-title class="text-subtitle-2">Fixed User Mapping</v-card-title>
                <v-card-text class="pt-0">
                  <v-table density="compact">
                    <thead>
                      <tr>
                        <th>CSV Users</th>
                        <th>Assigned Username</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr v-for="entry in FIXED_USER_ALIAS_ROWS" :key="entry.source">
                        <td>{{ entry.source }}</td>
                        <td>{{ entry.target }}</td>
                      </tr>
                    </tbody>
                  </v-table>
                  <div class="text-caption text-medium-emphasis mt-2">
                    Other values are imported as unassigned.
                  </div>
                </v-card-text>
              </v-card>

              <v-card variant="outlined">
                <v-card-title class="text-subtitle-2">Ignored by Default</v-card-title>
                <v-card-text class="pt-0">
                  <v-chip size="small" class="mr-1 mb-1" variant="tonal">Website</v-chip>
                  <v-chip size="small" class="mr-1 mb-1" variant="tonal">Daily View</v-chip>
                  <v-chip size="small" class="mr-1 mb-1" variant="tonal">So luong sp</v-chip>
                  <v-chip size="small" class="mr-1 mb-1" variant="tonal">Check hom nay</v-chip>
                </v-card-text>
              </v-card>
            </v-col>
          </v-row>
        </div>

        <div v-else>
          <v-row dense>
            <v-col cols="12" md="6">
              <v-select
                v-model="importDefaults.fallback_status_id"
                :items="statusItems"
                item-title="title"
                item-value="value"
                label="Fallback status (used when CSV status is empty)"
                clearable
                density="comfortable"
                variant="outlined"
              />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field
                v-model="importDefaults.fallback_account_type"
                label="Fallback account type"
                density="comfortable"
                variant="outlined"
              />
            </v-col>
            <v-col cols="12" md="2" class="d-flex align-center">
              <v-switch v-model="importDefaults.auto_assign_proxy" label="Auto proxy" color="primary" inset />
            </v-col>
          </v-row>

          <v-alert v-if="importMissingRequiredCount" type="warning" variant="tonal" class="mb-2">
            {{ importMissingRequiredCount }} row(s) are missing mail or pass and will be returned as errors.
          </v-alert>
          <v-alert v-if="importUnknownUserValues.length" type="info" variant="tonal" class="mb-3">
            Unknown Users values (first {{ importUnknownUserValues.length }}): {{ importUnknownUserValues.join(', ') }}
          </v-alert>

          <v-card variant="outlined" class="mb-3">
            <v-card-title class="text-subtitle-2">Preview (first 20 rows)</v-card-title>
            <v-card-text class="pt-0">
              <v-table density="compact" class="import-preview-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Mail</th>
                    <th>Pass</th>
                    <th>Status</th>
                    <th>Users</th>
                    <th>City</th>
                    <th>2FA</th>
                    <th>Note</th>
                    <th>Link URL</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="row in importPreviewRows" :key="row.row_index">
                    <td>{{ row.row_index }}</td>
                    <td>{{ row.mail || '-' }}</td>
                    <td>{{ row.pass ? '••••••••' : '-' }}</td>
                    <td>{{ row.status || '-' }}</td>
                    <td>{{ row.assigned_user || '-' }}</td>
                    <td>{{ row.city_login || '-' }}</td>
                    <td>{{ row.two_fa || '-' }}</td>
                    <td>{{ row.note || '-' }}</td>
                    <td>{{ row.link_url || '-' }}</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>

          <v-card v-if="importResult" variant="outlined">
            <v-card-title class="text-subtitle-2">
              Result: {{ importResult.created_count }} created / {{ importResult.skipped_count }} skipped / {{ importResult.error_count }} errors
            </v-card-title>
            <v-card-text class="pt-0">
              <v-table density="compact" class="import-result-table">
                <thead>
                  <tr>
                    <th>Row</th>
                    <th>Mail</th>
                    <th>Action</th>
                    <th>Reason</th>
                    <th>User</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in importResult.results.slice(0, 200)" :key="`${item.row_index}-${item.mail}`">
                    <td>{{ item.row_index }}</td>
                    <td>{{ item.mail || '-' }}</td>
                    <td>
                      <v-chip
                        size="x-small"
                        :color="item.action === 'created' ? 'green' : item.action === 'skipped' ? 'amber' : 'red'"
                        variant="tonal"
                      >
                        {{ item.action }}
                      </v-chip>
                    </td>
                    <td>{{ humanImportReason(item.reason) }}</td>
                    <td>{{ item.assigned_username || '-' }}</td>
                    <td>{{ item.status_label || '-' }}</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>
        </div>
      </v-card-text>

      <v-card-actions>
        <v-btn variant="text" @click="importOpen = false">Close</v-btn>
        <v-spacer />
        <v-btn v-if="importStep > 1" variant="tonal" @click="prevImportStep">Back</v-btn>
        <v-btn v-if="importStep < 3" color="primary" @click="nextImportStep">Next</v-btn>
        <v-btn v-else color="primary" :loading="importLoading" @click="runCsvImport">Import</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog v-model="quickCreateOpen" max-width="900">
    <v-card>
      <v-card-title>Quick Create Accounts</v-card-title>
      <v-card-text>
        <v-btn-toggle v-model="createMode" mandatory density="comfortable" color="primary" class="mb-4">
          <v-btn value="single">Single</v-btn>
          <v-btn value="bulk">Bulk Paste</v-btn>
        </v-btn-toggle>

        <v-row dense v-if="createMode === 'single'">
          <v-col cols="12" md="6"><v-text-field v-model="singleCreate.mail" label="Mail" /></v-col>
          <v-col cols="12" md="6"><v-text-field v-model="singleCreate.pass" label="Pass" /></v-col>
          <v-col cols="12" md="4"><v-text-field v-model="singleCreate.account_type" label="Type" /></v-col>
          <v-col cols="12" md="4"><v-text-field v-model="singleCreate.city_login" label="City" /></v-col>
          <v-col cols="12" md="4"><v-text-field v-model="singleCreate.two_fa" label="2FA" /></v-col>
          <v-col cols="12"><v-textarea v-model="singleCreate.note" label="Note" rows="2" /></v-col>
          <v-col cols="12" md="4">
            <v-select v-model="singleCreate.status_id" :items="statusItems" item-title="title" item-value="value" label="Status" />
          </v-col>
          <v-col cols="12" md="4" v-if="auth.isAdmin">
            <v-select v-model="singleCreate.assigned_user_id" :items="users" item-title="username" item-value="id" clearable label="Assign user" />
          </v-col>
          <v-col cols="12" md="4">
            <v-switch v-model="singleCreate.auto_assign_proxy" label="Auto assign proxy" inset />
          </v-col>
        </v-row>

        <v-row dense v-else>
          <v-col cols="12">
            <v-alert type="info" variant="tonal" class="mb-3">Format: mail|pass|type|city|note</v-alert>
            <v-textarea v-model="bulkCreate.text" rows="8" label="Bulk lines" />
          </v-col>
          <v-col cols="12" md="4">
            <v-select v-model="bulkCreate.status_id" :items="statusItems" item-title="title" item-value="value" label="Status" />
          </v-col>
          <v-col cols="12" md="4" v-if="auth.isAdmin">
            <v-select v-model="bulkCreate.assigned_user_id" :items="users" item-title="username" item-value="id" clearable label="Assign user" />
          </v-col>
          <v-col cols="12" md="4">
            <v-switch v-model="bulkCreate.auto_assign_proxy" label="Auto assign proxy" inset />
          </v-col>
        </v-row>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="quickCreateOpen = false">Cancel</v-btn>
        <v-btn color="primary" :loading="creating" @click="runQuickCreate">Create</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-snackbar v-model="toast.show" :color="toast.color" location="top right" timeout="2200">
    {{ toast.text }}
  </v-snackbar>
</template>

<style scoped>
.accounts-shell {
  border-radius: 22px;
  border: 2px solid #121212;
  background: #fffae5;
}

.bulk-bar {
  position: sticky;
  top: 8px;
  z-index: 4;
  background: #fff4cf;
  border: 2px solid #121212 !important;
  backdrop-filter: blur(2px);
}

.accounts-grid :deep(.v-table__wrapper > table > thead > tr > th) {
  position: sticky;
  top: 0;
  z-index: 2;
  background: #fff4cf;
  border-bottom: 2px solid #eadcb2;
}

.accounts-grid :deep(.v-table__wrapper > table) {
  table-layout: fixed;
}

.accounts-grid :deep(.v-table__wrapper > table > tbody > tr.accounts-row:hover) {
  background: #fff2d8;
}

.accounts-grid :deep(.v-table__wrapper > table > tbody > tr.accounts-row-selected) {
  background: #ffe7be;
}

.accounts-grid :deep(.v-table__wrapper > table > tbody > tr.accounts-row) {
  cursor: pointer;
}

.column-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: relative;
}

.column-header-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.resize-handle {
  width: 8px;
  min-width: 8px;
  cursor: col-resize;
  align-self: stretch;
  margin-right: -4px;
}

.resize-handle:hover {
  background: rgba(14, 116, 144, 0.25);
}

.column-cell {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.column-config-list {
  max-height: 360px;
  overflow: auto;
  border: 2px solid #eadcb2;
  border-radius: 8px;
}

.column-config-row {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 4px 10px;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.column-config-row:last-child {
  border-bottom: 0;
}

.column-config-row:hover {
  background: #fff2d8;
}

.account-drawer :deep(.v-navigation-drawer__content) {
  overflow: hidden;
}

.drawer-shell {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.drawer-header {
  padding: 14px 14px 8px;
  border-bottom: 2px solid #eadcb2;
  background: #fff4cf;
}

.drawer-body {
  flex: 1;
  overflow: auto;
  padding: 12px;
}

.drawer-footer {
  padding: 10px 12px;
  border-top: 2px solid #eadcb2;
  background: #fff4cf;
}

.import-preview-table,
.import-result-table {
  max-height: 320px;
  overflow: auto;
}
</style>
