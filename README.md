# المكتب (My Office) - POS Ledger System

A grocery store ledger application (Ath-Thaman) for managing debts, payments, and cash sales.

## Project Structure

```
my-office/
├── src/              # Source code
│   ├── types/        # TypeScript types from S2 Contract
│   ├── store/        # Append-only ledger storage (localStorage)
│   ├── engine/       # Net position calculation engine
│   ├── import/       # Data import utilities
│   └── ui/           # React UI components
├── tests/            # Test suites
│   ├── net-engine/   # NetEngine unit tests
│   ├── hr-coverage/  # Hard requirement constraint tests
│   └── e2e/          # End-to-end user flow tests
├── config/           # Configuration files
├── scripts/          # Build and utility scripts
├── docs/             # Project documentation
├── package.json      # Dependencies and scripts
├── tsconfig.json     # TypeScript configuration
├── vite.config.ts    # Vite build configuration
├── vitest.config.ts  # Vitest testing configuration
└── index.html        # HTML entry point
```

## Setup

```bash
npm install
npm run dev      # Start development server
npm test         # Run tests
npm run build    # Build for production
```

## Key Features

- Append-only ledger storage (no updates/deletes)
- Offline-first design (localStorage only)
- Debt/payment tracking for clients and suppliers
- Cash sales recording
- Account balance calculation with overpayment handling
- Daily transaction log view

## Architecture

- **Data Layer**: Store (localStorage)
- **Logic Layer**: NetEngine (calculations)
- **UI Layer**: React components
- **Testing**: Vitest with jsdom

All operations are offline (HR-1) and conform to the POS API contract specifications.
