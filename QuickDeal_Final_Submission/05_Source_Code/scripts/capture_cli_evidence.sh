#!/usr/bin/env bash
# Captures READ-ONLY Salesforce CLI evidence for the QuickDeal Part A screenshot pack.
# Every command here only reads (SOQL/SOSL queries, test-result and deploy-report lookups).
# No records or metadata are created, changed or deleted.
#
# Usage: bash scripts/capture_cli_evidence.sh [org-alias]   (default: QuickDeal)
# Output: evidence/cli/<ID>.txt, each with the exact command, timestamp and verbatim output.

set -u
ORG="${1:-QuickDeal}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/evidence/cli"
mkdir -p "$OUT"

# Strip account identifiers from CLI output (usernames / emails), keep everything else verbatim.
redact() { grep -viE '^\s*(username|user email|run as user)\b' | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/<redacted-username>/g'; }

cap() { # cap ID TITLE -- command...
  local id="$1" title="$2"; shift 3
  {
    echo "# $id - $title"
    echo "# Captured: $(date '+%Y-%m-%d %H:%M:%S %Z') | Org alias: $ORG | read-only"
    echo "\$ $*"
    echo
    "$@" 2>&1 | redact
  } > "$OUT/$id.txt"
  echo "captured $id"
}

q() { sf data query --target-org "$ORG" --query "$1"; }

cd "$ROOT"

cap A1_CLI "ORD-1001 roll-up fields and its order items" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT Name, Total_Amount__c, Item_Count__c FROM Order__c WHERE Name = 'ORD-1001'\";
sf data query --target-org '$ORG' --query \"SELECT Order__r.Name, Product__r.Name, Quantity__c, Unit_Price__c, Line_Total__c FROM Order_Item__c WHERE Order__r.Name = 'ORD-1001' ORDER BY Product__r.Name\""

cap A2_CLI "Record counts and control totals after the data load" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT COUNT(Id) accounts FROM Account WHERE Customer_Code__c IN ('C001','C002','C003','C004')\";
sf data query --target-org '$ORG' --query \"SELECT COUNT(Id) products FROM Product__c WHERE Product_Code__c LIKE 'P00%'\";
sf data query --target-org '$ORG' --query \"SELECT COUNT(Id) orders, SUM(Total_Amount__c) gross FROM Order__c WHERE Name IN ('ORD-1001','ORD-1002','ORD-1003','ORD-1004','ORD-1005','ORD-1006')\";
sf data query --target-org '$ORG' --query \"SELECT SUM(Net_Amount__c) netNonCancelled, COUNT(Id) orders FROM Order__c WHERE Name IN ('ORD-1001','ORD-1002','ORD-1003','ORD-1004','ORD-1005','ORD-1006') AND Status__c != 'Cancelled'\";
sf data query --target-org '$ORG' --query \"SELECT COUNT(Id) items, SUM(Quantity__c) units FROM Order_Item__c WHERE Order__r.Name IN ('ORD-1001','ORD-1002','ORD-1003','ORD-1004','ORD-1005','ORD-1006')\""

cap A3_CLI "Formula field values on the seed orders" -- \
  sf data query --target-org "$ORG" --query "SELECT Name, Status__c, Total_Amount__c, Discount_Percent__c, Net_Amount__c, Priority_Label__c, Account_Industry__c, Days_Open__c FROM Order__c WHERE Name IN ('ORD-1001','ORD-1002','ORD-1003','ORD-1004','ORD-1005','ORD-1006') ORDER BY Name"

cap A3_CLI_RULES "Active validation rules (Tooling API)" -- \
  sf data query --target-org "$ORG" --use-tooling-api --query "SELECT ValidationName, Active, ErrorMessage, EntityDefinition.QualifiedApiName FROM ValidationRule WHERE EntityDefinition.QualifiedApiName IN ('Order__c','Order_Item__c') ORDER BY ValidationName"

cap A4_CLI "Users, roles, permission set group assignments and ORD-1005 manual share" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT Name, UserRole.Name, Profile.Name, IsActive FROM User WHERE LastName IN ('Nair','Rao','Kumar') AND UserRole.Name != null ORDER BY Name\";
sf data query --target-org '$ORG' --query \"SELECT Assignee.Name, PermissionSet.Name, PermissionSetGroup.DeveloperName FROM PermissionSetAssignment WHERE Assignee.LastName IN ('Nair','Rao','Kumar') AND PermissionSet.IsOwnedByProfile = false ORDER BY Assignee.Name\";
sf data query --target-org '$ORG' --query \"SELECT Parent.Name, UserOrGroup.Name, AccessLevel, RowCause FROM Order__Share WHERE Parent.Name = 'ORD-1005' AND RowCause = 'Manual'\""

cap A6_CLI "Active flows and approval process" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT ApiName, Label, ProcessType, IsActive FROM FlowDefinitionView WHERE ApiName IN ('Create_Follow_up_Task','Order_Submitted_Follow_up','Cancel_Order') ORDER BY ApiName\";
sf data query --target-org '$ORG' --query \"SELECT DeveloperName, Name, State, TableEnumOrId FROM ProcessDefinition WHERE DeveloperName = 'High_Value_Order_Approval'\""

cap A8_CLI "Apex test run 707gK00001FuaCz results and code coverage" -- \
  sf apex get test --target-org "$ORG" --test-run-id 707gK00001FuaCz --code-coverage

cap A9_CLI "A9 SOQL tasks 1-4 and SOSL task 5" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT Name, Net_Amount__c FROM Order__c WHERE Net_Amount__c >= 100000 ORDER BY Name\";
sf data query --target-org '$ORG' --query \"SELECT Name, (SELECT Name FROM Orders__r ORDER BY Name) FROM Account WHERE Customer_Code__c != null ORDER BY Name\";
sf data query --target-org '$ORG' --query \"SELECT Product__r.Name, Quantity__c, Order__r.Account__r.Name FROM Order_Item__c WHERE Order__r.Name = 'ORD-1005' ORDER BY Product__r.Name\";
sf data query --target-org '$ORG' --query \"SELECT Status__c, COUNT(Id) orderCount, SUM(Total_Amount__c) totalAmount FROM Order__c WHERE Name IN ('ORD-1001','ORD-1002','ORD-1003','ORD-1004','ORD-1005','ORD-1006') GROUP BY Status__c\";
sf data search --target-org '$ORG' --query \"FIND {Nova} IN NAME FIELDS RETURNING Account(Name, Industry)\""

cap A10_CLI "Reports, dashboard, opportunity and campaign member" -- bash -c "
sf data query --target-org '$ORG' --query \"SELECT Name, Format FROM Report WHERE FolderName = 'QuickDeal Reports' ORDER BY Name\";
sf data query --target-org '$ORG' --query \"SELECT Title, Type FROM Dashboard WHERE DeveloperName = 'QuickDeal_Sales_Overview'\";
sf data query --target-org '$ORG' --query \"SELECT Name, Amount, StageName, Account.Name FROM Opportunity WHERE Name = 'Zenith Logistics - Laptop Refresh'\";
sf data query --target-org '$ORG' --query \"SELECT Product2.Name, Quantity, UnitPrice, TotalPrice FROM OpportunityLineItem WHERE Opportunity.Name = 'Zenith Logistics - Laptop Refresh'\";
sf data query --target-org '$ORG' --query \"SELECT Campaign.Name, Campaign.IsActive, Contact.Name, Status FROM CampaignMember WHERE Campaign.Name = 'Nov Tech Refresh'\""

cap A11_CLI "orderSummary LWC bundle and Order record page (Tooling API)" -- bash -c "
sf data query --target-org '$ORG' --use-tooling-api --query \"SELECT DeveloperName, ApiVersion FROM LightningComponentBundle WHERE DeveloperName = 'orderSummary'\";
sf data query --target-org '$ORG' --use-tooling-api --query \"SELECT DeveloperName, MasterLabel, Type, EntityDefinitionId FROM FlexiPage WHERE DeveloperName = 'Order_Record_Page'\""

cap A12_CLI "Deployment report for 0AfgK00000fBEo1SAG and local Git history" -- bash -c "
sf project deploy report --target-org '$ORG' --job-id 0AfgK00000fBEo1SAG;
echo; echo '\$ git log --oneline'; git -C '$ROOT' log --oneline"

echo "Done. Files in $OUT"
