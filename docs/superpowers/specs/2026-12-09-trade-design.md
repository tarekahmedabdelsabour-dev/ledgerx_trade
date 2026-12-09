# LedgerX Trade (import / export) — design

## Intent
Offices and companies that import and export in Egypt lose time and margin on paperwork they track in Excel and email:
the shipment file, the pre-registration steps (ACI / Nafeza / UCR), missing documents, the real cost and profit of a
deal, letters of credit, and containers waiting at the port. This app adds that on top of ERPNext, without duplicating
what ERPNext already has (purchase/sales documents, multi-currency, Incoterm, Landed Cost Voucher).
Source: the user's research file (desk research, no interviews: treated as hypotheses).

## Goals
1. Release 1: one **Trade Shipment** file per shipment; Egyptian path fields; a required-documents checklist with
   missing alerts and bulk upload; shipment costs with a real profit per shipment; costs booked into a Landed Cost Voucher.
2. Release 2: **Letters of credit** (dates, amendments, document compliance, available balance, alerts); **HS codes**
   with duty rates entered by the user and a duty estimate.
3. Release 3: **Containers**, free days, **demurrage** from the shipping line's tariff, alerts, shipment event timeline.

## Non-goals / anti-goals
- No live connection to Nafeza, ACI, UCR, banks or shipping lines. Their numbers and statuses are typed by hand.
  The app never claims a submission happened.
- No tariff, duty rate, deadline or penalty is built in as a fact. Every such value lives in settings or master data,
  is entered by the user, and duty rates carry a reviewed flag (role Trade Customs Reviewer). The only defaults are
  generic and labelled "check with your customs broker" (ACI lead hours 8, LC presentation days 21).
- Not a customs-broker system and not a freight-forwarder quoting tool.

## Approaches considered
A. One new app `ledgerx_trade` with its own doctypes, linking to ERPNext documents (chosen: matches the legal app,
   keeps ERPNext upgradable). B. Extend ERPNext's own Shipment doctype with custom fields (rejected: that doctype is
   for courier parcels, and custom fields on it fight upgrades). C. Only reports on ERPNext data (rejected: nothing to hold
   ACI/LC/container state).

## Design
- Roles: Trade Admin, Trade Manager, Trade Staff, Trade Accountant, Trade Customs Reviewer. Company-wide data (no
  per-record scoping); the accountant reads and books costs; staff create and edit; only Trade Admin deletes.
- Pure Python engines (no frappe) hold every rule and are unit-tested: `costs` (currency conversion, profit),
  `aci` (deadline), `documents` (checklist merge, missing list), `lc` (balance, presentation deadline, status checks),
  `duty` (estimate), `demurrage` (tiered tariff), `uploads` (safe file intake).
- Whitelisted writes are POST with permission checks; rows that hand out numbers or book money are locked.
- Costs are booked once: a cost line remembers its Landed Cost Voucher; the voucher is created as a draft for the
  accountant to review and submit.
- Profit per shipment = linked Sales Invoices (net, company currency) − linked Purchase Invoices (net, which never
  contain landed cost) − all shipment cost lines (company currency, foreign-exchange differences may be negative).
  Booking a cost into a Landed Cost Voucher does not change this number, so nothing is counted twice.
- Daily scheduler: missing documents near arrival, ACI step not submitted near deadline, LC expiry / latest shipment,
  container free days ending. One ToDo per item per day, idempotent.

## Left to the builder
Field names, report layouts, Arabic wording.
