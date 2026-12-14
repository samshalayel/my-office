// Store implementation - append-only ledger storage
// Ref: HR-1, HR-3, ADR-2

import { Entry, Account, UUID } from '../types';

export class Store {
  private static ENTRIES_KEY = 'ledger:entries';
  private static ACCOUNTS_KEY = 'ledger:accounts';

  static appendEntry(entry: Entry): void {
    const entries = this.readAllEntries();
    entries.push(entry);
    localStorage.setItem(this.ENTRIES_KEY, JSON.stringify(entries));
  }

  static readAllEntries(): Entry[] {
    const data = localStorage.getItem(this.ENTRIES_KEY);
    return data ? JSON.parse(data) : [];
  }

  static readEntryById(id: UUID): Entry | undefined {
    return this.readAllEntries().find(e => e.id === id);
  }

  static readEntriesByAccountId(accountId: UUID): Entry[] {
    return this.readAllEntries().filter(e => e.accountId === accountId);
  }

  static readEntriesByDay(date: Date): Entry[] {
    const dayStart = new Date(date);
    dayStart.setHours(0, 0, 0, 0);
    const dayEnd = new Date(date);
    dayEnd.setHours(23, 59, 59, 999);

    return this.readAllEntries().filter(e => {
      const ts = new Date(e.ts);
      return ts >= dayStart && ts <= dayEnd;
    });
  }

  static appendAccount(account: Account): void {
    const accounts = this.readAllAccounts();
    accounts.push(account);
    localStorage.setItem(this.ACCOUNTS_KEY, JSON.stringify(accounts));
  }

  static readAllAccounts(): Account[] {
    const data = localStorage.getItem(this.ACCOUNTS_KEY);
    return data ? JSON.parse(data) : [];
  }

  static readAccountById(id: UUID): Account | undefined {
    return this.readAllAccounts().find(a => a.id === id);
  }

  static clear(): void {
    localStorage.removeItem(this.ENTRIES_KEY);
    localStorage.removeItem(this.ACCOUNTS_KEY);
  }
}
