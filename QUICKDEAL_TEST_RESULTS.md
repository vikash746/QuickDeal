# QuickDeal Salesforce Assessment — Test Results Log

All tests executed live against `QuickDeal` (`00DgK00000hpzezUAA`, API v68.0). Sample seed records (`ORD-1001`–`ORD-1006`) were **not** mutated.

## A2 — Data Management & Control Totals
| Check | Expected | Actual | Result |
|---|---|---|---|
| `Account` import (4 rows) | 4 succeeded, 0 failed | 4 succeeded, 0 failed (`750gK00000sETW6QAO`) | **PASS** |
| `Product__c` import (6 rows) | 6 succeeded, 0 failed | 6 succeeded, 0 failed (`750gK00000sDTpvQAG`) | **PASS** |
| `Order__c` import (6 rows) | 6 succeeded, 0 failed | 6 succeeded, 0 failed (`750gK00000sFEGTQA4`) | **PASS** |
| `Order_Item__c` import (11 rows) | 11 succeeded, 0 failed | 11 succeeded, 0 failed (`750gK00000sEQXjQAO`) | **PASS** |
| `ORD-1001` roll-ups | `Total_Amount__c = 134,000`, `Item_Count__c = 2` | `134,000`, `2` | **PASS** |
| Total units across 11 items | 66 | 66 | **PASS** |
| Gross value (all 6 orders) | 484,500 | 484,500 | **PASS** |
| Net value (5 non-cancelled orders) | 403,550 | 403,550 | **PASS** |

## A3 — Formula Fields & Validation Rules
| Test ID | Scenario | Expected | Actual | Result |
|---|---|---|---|---|
| A3-F1 | `ORD-1001` formulas | Net 127,300, High Value, IT Services | Net 127,300, High Value, IT Services | **PASS** |
| A3-F2 | `ORD-1002` formulas | Net 43,000, Standard, Retail | Net 43,000, Standard, Retail | **PASS** |
| A3-F3 | `ORD-1003` formulas | Net 114,750, High Value, Healthcare | Net 114,750, High Value, Healthcare | **PASS** |
| A3-F4 | `ORD-1005` formulas | Net 76,000, Standard, Education | Net 76,000, Standard, Education | **PASS** |
| A3-V1 | `Discount_Percent__c = 35` | Blocked: `Discount must be between 0 and 30 percent.` | Blocked with exact message | **PASS** |
| A3-V2 | `Discount_Percent__c = -5` | Blocked: `Discount must be between 0 and 30 percent.` | Blocked with exact message | **PASS** |
| A3-V3 | `Discount_Percent__c = 12.5` | Save allowed (rolled back) | `success=true` | **PASS** |
| A3-V4 | `Cancelled` + blank reason | Blocked: `Please enter a cancellation reason before cancelling the order.` | Blocked with exact message | **PASS** |
| A3-V5 | `Cancelled` + reason filled | Save allowed (rolled back) | `success=true` | **PASS** |
| A3-V6 | `Order_Item__c.Quantity__c = 0` | Blocked: `Quantity must be greater than zero.` | Blocked with exact message | **PASS** |
| A3-V7 | `Order_Item__c.Quantity__c = -2` | Blocked: `Quantity must be greater than zero.` | Blocked with exact message | **PASS** |
| A3-V8 | `Order_Item__c.Quantity__c = 3` | Save allowed (rolled back) | `success=true` | **PASS** |

## A4 — Security & Access Management (All 5 Acceptance Scenarios)
| Scenario | Expected | Actual (Verified via `ObjectPermissions`, `FieldPermissions`, `UserRecordAccess`) | Result |
|---|---|---|---|
| Meera opens own order & edits `Discount_Percent__c` | Read-only | `Sales_Team`: `Discount_Percent__c` `R=true, E=false` | **PASS** |
| Meera checks Delete on own order | Delete muted | `Sales_Team`: `Order__c` `R=true C=true E=true D=false`; `MEERA_ON_OWN_DRAFT: D=false` | **PASS** |
| Karthik opens Meera's order & edits `Discount_Percent__c` | Edit allowed (Role Hierarchy + `Order_Approver`); Delete stays muted | `Sales_Manager_Access`: `Order__c` `D=false`, `Discount_Percent__c` `R=true, E=true`; `KARTHIK_ON_MEERA_DRAFT: R=true E=true D=false` | **PASS** |
| Ravi opens Orders list view | Sees only `Approved` (rule) + `ORD-1005` (manual share) | Seed orders: only `ORD-1005` readable (`Read=true, Edit=false`); committed temp `Approved` order (`a08gK00001627uHQAQ`): `HasReadAccess=true, HasEditAccess=false, HasDeleteAccess=false` (cleaned up) | **PASS** |
| Ravi tries to edit `ORD-1005` | Read-only | `ORD-1005`: `Read=true, Edit=false, Delete=false`; `Order_Warehouse_ReadOnly` grants Read-only | **PASS** |

## A6 — Flows & Approval Process (Live Isolated Test Records, Cleaned Up)
| Test | Expected | Actual | Result |
|---|---|---|---|
| Standard Order (`ORD-1009`, Net 40,000) `Draft` → `Submitted` | Task: `Follow up on order ORD-1009`, `Normal`, Due `TODAY()+3` | `STD_TASK_COUNT=1`, `Subject=Follow up on order ORD-1009`, `Priority=Normal`, `Due=2026-12-23` | **PASS** |
| High Value Order (`ORD-1010`, Net 123,500) `Draft` → `Submitted` | Task: `Review high-value order ORD-1010`, `High`, Due `TODAY()+1` + Approval submitted to Karthik | `HV_TASK_COUNT=1`, `Priority=High`, `Due=2026-12-21`, `HV_APPROVAL_STATUS=Pending`, `Actor=005gK0000BhmwEcQQI` (Karthik) | **PASS** |
| Karthik approves `ORD-1010` | `Status__c = Approved` | `HV_APPROVE_SUCCESS=true`, `STATUS_AFTER_APPROVE=Approved` | **PASS** |
| Karthik rejects test HV order | `Status__c = Draft` | `HV_REJECT_SUCCESS=true`, `STATUS_AFTER_REJECT=Draft` | **PASS** |

## A7, A8 & A11 — Apex Unit Tests (`0AfgK00000fBEo1SAG` & Final Run `707gK00001FuaCz`)
- **Final Test Run ID:** `707gK00001FuaCz` — **10/10 Passed** (8 test methods + 2 `@TestSetup` runs, `0` failing, `0` skipped, **`92%` org-wide coverage**, `97 / 105` lines).
| Test Class | Test Method | Result |
|---|---|---|
| `OrderTriggerTest` | `shipOrder_reducesStock` | **PASS** |
| `OrderTriggerTest` | `shipOrder_insufficientStock_blocked` | **PASS** |
| `OrderTriggerTest` | `shipOrders_bulk200` | **PASS** |
| `OrderTriggerTest` | `nonShipStatus_noStockChange` | **PASS** |
| `OrderTriggerTest` | `discountValidation_blocksAbove30` | **PASS** |
| `OrderTriggerTest` | `shipOrders_competingPartialSuccess` | **PASS** |
| `OrderSummaryControllerTest` | `getSummary_returnsExpectedValuesAndItems` | **PASS** |
| `OrderSummaryControllerTest` | `getSummary_nullOrderId_throwsException` | **PASS** |

**Code Coverage:**
- `OrderTrigger`: **100%** (1/1 lines)
- `OrderTriggerHandler`: **90.7%** (68/75 lines)
- `OrderSummaryController`: **96.6%** (28/29 lines)
- `InsufficientStockException`: **100%** (0/0 executable lines)

## A9 — SOQL & SOSL Results
| # | Query Type | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | High Value SOQL (`Net_Amount__c >= 100000`) | `ORD-1001` (127,300), `ORD-1003` (114,750) | Exact match (2 rows) | **PASS** |
| 2 | Parent-to-child (`Account` → `Orders__r`) | Apex (1001, 1004), BrightEdge (1002, 1006), Nova (1003), Orion (1005) | Exact match (4 rows) | **PASS** |
| 3 | Child-to-parent (`Order_Item__c` on `ORD-1005`) | Laptop Pro 14 qty 1 Orion, USB-C Dock qty 2 Orion | Exact match (2 rows) | **PASS** |
| 4 | Aggregate (`COUNT`, `SUM(Total_Amount__c)` by `Status__c`) | Shipped 3/311,500; Submitted 2/123,000; Cancelled 1/50,000 | Exact match (3 groups) | **PASS** |
| 5 | SOSL (`FIND {Nova} IN NAME FIELDS RETURNING Account`) | `Nova Healthcare` (`Healthcare`) | Exact match (1 row) | **PASS** |

## A10 — Sales Cloud Touchpoint
| Check | Expected | Actual | Result |
|---|---|---|---|
| Standard `Product2` + Standard Price Book | `Laptop Pro 14` @ ₹65,000 | `01tgK00000GlPJVQA3` / `01ugK000007e697QAA` | **PASS** |
| Lead conversion → Account, Contact, Opp | `Zenith Logistics`, `Kavya Rao`, `Zenith Logistics - Laptop Refresh` | `LEAD_CONVERT_SUCCESS=true` | **PASS** |
| Opportunity Line Item (`10 × 65,000`) | Amount = `650,000`, Stage = `Prospecting` | `AMOUNT=650000.00`, `STAGE=Prospecting` | **PASS** |
| Campaign `Nov Tech Refresh` + Campaign Member | Active campaign (`In Progress`) with Kavya Rao (`Sent`) | `Campaign` `701gK000023ucsfQAA` (`IsActive=true`, `Status=In Progress`, `NumberOfContacts=1`), `CampaignMember` `00vgK00000Qh7iPQAR` (`Status=Sent`, `Kavya Rao` - `Zenith Logistics`) | **PASS** |
