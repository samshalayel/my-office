// Core types from S2 Contract
export type UUID = string;
export type ISODateTime = string;

export type EntryType = 'debt_client' | 'debt_supplier' | 'payment_from_client' | 'payment_to_supplier' | 'cash_sale' | 'opening';

export interface Account {
  id: UUID;
  name: string;
  type: 'client' | 'supplier';
  createdAt: ISODateTime;
}

export interface Entry {
  id: UUID;
  type: EntryType;
  accountId?: UUID;
  amount: number;
  ts: ISODateTime;
  note?: string;
  linkedTo?: UUID;
}

export interface NewEntry {
  type: EntryType;
  accountId?: UUID;
  amount: number;
  ts?: ISODateTime;
  note?: string;
}

export interface EntryResult {
  ok: boolean;
  entry?: Entry;
  errors?: string[];
}

export interface DerivedBalance {
  totalDebt: number;
  totalPaid: number;
  balance: number;
}

export interface AccountSummary {
  account: Account;
  summary: DerivedBalance;
  entries: Array<Entry & { corrected?: boolean }>;
}

export interface DayLogRow {
  entryId: UUID;
  ts: ISODateTime;
  type: EntryType;
  label: string;
  amount: number;
  accountId?: UUID;
}

// [base-T16] OAuth types
export interface OAuthToken {
  accessToken: string;
  refreshToken?: string;
  expiresAt: number;
  scope: string[];
}

export interface OAuthResult {
  success: boolean;
  token?: OAuthToken;
  error?: string;
}
