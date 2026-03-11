import http from '@/api/http';
import type {
  Account,
  AccountImportPayload,
  AccountImportResponse,
  PagedResponse,
  ProxyItem,
  StatusOption,
  SummaryReport,
  User,
} from '@/types';

export interface AccountListQuery {
  page: number;
  page_size: number;
  user_id?: string;
  status_id?: number;
  account_type?: string;
  hide_dead?: boolean;
  search?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface AccountCreatePayload {
  mail: string;
  pass: string;
  account_type?: string;
  city_login?: string;
  note?: string;
  two_fa?: string;
  status_id: number;
  assigned_user_id?: string | null;
  proxy_id?: number | null;
  auto_assign_proxy?: boolean;
}

export interface AccountPatchPayload {
  mail?: string;
  pass?: string;
  account_type?: string | null;
  city_login?: string | null;
  note?: string | null;
  two_fa?: string | null;
  status_id?: number;
  assigned_user_id?: string | null;
  proxy_id?: number | null;
}

export interface ProxyPayload {
  provider: string;
  host: string;
  port: number;
  username?: string | null;
  password?: string | null;
  city?: string | null;
  note?: string | null;
  is_active?: boolean;
}

export interface StatusPayload {
  key?: string;
  label?: string;
  color?: string;
  is_active?: boolean;
}

export interface UserPayload {
  username?: string;
  password?: string;
  role?: 'admin' | 'user';
  is_active?: boolean;
}

export async function fetchAccounts(query: AccountListQuery): Promise<PagedResponse<Account>> {
  const { data } = await http.get<PagedResponse<Account>>('/accounts', { params: query });
  return data;
}

export async function fetchAccount(id: number): Promise<Account> {
  const { data } = await http.get<Account>(`/accounts/${id}`);
  return data;
}

export async function createAccount(payload: AccountCreatePayload): Promise<Account> {
  const { data } = await http.post<Account>('/accounts', payload);
  return data;
}

export async function patchAccount(id: number, payload: AccountPatchPayload): Promise<Account> {
  const { data } = await http.patch<Account>(`/accounts/${id}`, payload);
  return data;
}

export async function deleteAccount(id: number): Promise<void> {
  await http.delete(`/accounts/${id}`);
}

export async function assignUser(id: number, userId: string | null): Promise<Account> {
  const { data } = await http.post<Account>(`/accounts/${id}/assign-user`, { user_id: userId });
  return data;
}

export async function assignProxy(id: number, proxyId: number | null): Promise<Account> {
  const { data } = await http.post<Account>(`/accounts/${id}/assign-proxy`, { proxy_id: proxyId });
  return data;
}

export async function bulkStatus(accountIds: number[], statusId: number): Promise<void> {
  await http.post('/accounts/bulk-status', { account_ids: accountIds, status_id: statusId });
}

export async function bulkAssign(accountIds: number[], userId: string | null): Promise<void> {
  await http.post('/accounts/bulk-assign', { account_ids: accountIds, user_id: userId });
}

export async function bulkAssignProxy(accountIds: number[], proxyId: number | null): Promise<void> {
  await http.post('/accounts/bulk-assign-proxy', { account_ids: accountIds, proxy_id: proxyId });
}

export async function importAccountsCsv(payload: AccountImportPayload): Promise<AccountImportResponse> {
  const { data } = await http.post<AccountImportResponse>('/accounts/import-csv', payload);
  return data;
}

export async function fetchUsers(page = 1, pageSize = 20): Promise<PagedResponse<User>> {
  const { data } = await http.get<PagedResponse<User>>('/users', { params: { page, page_size: pageSize } });
  return data;
}

export async function createUser(payload: Required<Pick<UserPayload, 'username' | 'password' | 'role'>> & Pick<UserPayload, 'is_active'>): Promise<User> {
  const { data } = await http.post<User>('/users', payload);
  return data;
}

export async function updateUser(id: string, payload: UserPayload): Promise<User> {
  const { data } = await http.patch<User>(`/users/${id}`, payload);
  return data;
}

export async function deleteUser(id: string): Promise<void> {
  await http.delete(`/users/${id}`);
}

export async function fetchProxies(page = 1, pageSize = 20): Promise<PagedResponse<ProxyItem>> {
  const { data } = await http.get<PagedResponse<ProxyItem>>('/proxies', {
    params: { page, page_size: pageSize },
  });
  return data;
}

export async function createProxy(payload: ProxyPayload): Promise<ProxyItem> {
  const { data } = await http.post<ProxyItem>('/proxies', payload);
  return data;
}

export async function updateProxy(id: number, payload: ProxyPayload): Promise<ProxyItem> {
  const { data } = await http.patch<ProxyItem>(`/proxies/${id}`, payload);
  return data;
}

export async function deleteProxy(id: number): Promise<void> {
  await http.delete(`/proxies/${id}`);
}

export async function fetchStatusOptions(page = 1, pageSize = 100): Promise<PagedResponse<StatusOption>> {
  const { data } = await http.get<PagedResponse<StatusOption>>('/status-options', {
    params: { page, page_size: pageSize, active_only: false },
  });
  return data;
}

export async function createStatusOption(payload: Required<Pick<StatusPayload, 'key' | 'label'>> & Pick<StatusPayload, 'color' | 'is_active'>): Promise<StatusOption> {
  const { data } = await http.post<StatusOption>('/status-options', payload);
  return data;
}

export async function updateStatusOption(id: number, payload: StatusPayload): Promise<StatusOption> {
  const { data } = await http.patch<StatusOption>(`/status-options/${id}`, payload);
  return data;
}

export async function deleteStatusOption(id: number): Promise<void> {
  await http.delete(`/status-options/${id}`);
}

export async function fetchSummaryReport(): Promise<SummaryReport> {
  const { data } = await http.get<SummaryReport>('/reports/summary');
  return data;
}
