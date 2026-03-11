export type Role = 'admin' | 'user';

export interface User {
  id: string;
  username: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface PagedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface Account {
  id: number;
  mail: string;
  pass: string;
  account_type: string | null;
  info_acc: Record<string, unknown> | null;
  city_login: string | null;
  two_fa: string | null;
  note: string | null;
  status_id: number;
  status_key: string | null;
  status_label: string | null;
  assigned_user_id: string | null;
  assigned_username: string | null;
  proxy_id: number | null;
  proxy_host: string | null;
  proxy_port: number | null;
  proxy_username: string | null;
  proxy_password: string | null;
  proxy_string: string | null;
  created_at: string;
  updated_at: string;
}

export interface AccountImportMapping {
  mail: string;
  pass: string;
  status?: string | null;
  assigned_user?: string | null;
  city_login?: string | null;
  two_fa?: string | null;
  note?: string | null;
  link_url?: string | null;
  account_type?: string | null;
}

export interface AccountImportDefaults {
  fallback_status_id?: number | null;
  fallback_account_type?: string | null;
  auto_assign_proxy?: boolean;
}

export interface AccountImportPayload {
  rows: Array<Record<string, string>>;
  mapping: AccountImportMapping;
  defaults: AccountImportDefaults;
}

export interface AccountImportResult {
  row_index: number;
  mail: string | null;
  action: 'created' | 'skipped' | 'error';
  reason: string;
  assigned_username: string | null;
  status_label: string | null;
}

export interface AccountImportResponse {
  total_rows: number;
  created_count: number;
  skipped_count: number;
  error_count: number;
  results: AccountImportResult[];
}

export interface StatusOption {
  id: number;
  key: string;
  label: string;
  color: string;
  is_active: boolean;
  created_at: string;
}

export interface ProxyItem {
  id: number;
  provider: string;
  host: string;
  port: number;
  username: string | null;
  password: string | null;
  city: string | null;
  note: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SummaryReport {
  total_accounts: number;
  dead_count: number;
  by_status: Array<{
    status_id: number;
    status_key: string;
    status_label: string;
    count: number;
  }>;
  by_user: Array<{
    user_id: string;
    username: string;
    count: number;
  }>;
}
