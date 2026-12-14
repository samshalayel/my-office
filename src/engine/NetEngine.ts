// Net engine - implements C-4 contract
// Ref: DEV-1, BR-3, BR-6
// The mandatory equation: net = (Σ in − Σ out) − Σ (commitment − settlements)

import { Entry, UUID, DerivedBalance } from '../types';
import { Store } from '../store/Store';

export class NetEngine {
  static calculateNetPosition(accountId: UUID): DerivedBalance {
    const entries = Store.readEntriesByAccountId(accountId);

    let totalDebt = 0;
    let totalPaid = 0;

    entries.forEach(entry => {
      switch (entry.type) {
        case 'debt_client':
        case 'debt_supplier':
        case 'opening':
          totalDebt += entry.amount;
          break;
        case 'payment_from_client':
        case 'payment_to_supplier':
          totalPaid += entry.amount;
          break;
        case 'cash_sale':
          break;
      }
    });

    const balance = totalDebt - totalPaid;

    return {
      totalDebt,
      totalPaid,
      balance,
    };
  }
}
