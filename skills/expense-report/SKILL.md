---
name: expense-report
description: Turn raw expenses into a finished expense report that follows company policy. Use when the user asks for an expense report or asks which expenses can be reimbursed.
---

# Expense report

1. Call the `list_expenses` tool to get the raw expenses. Never invent any.
2. Read `references/policy.md`. It holds the limits and the approval code.
3. Check every expense against the policy.
4. Write the report in exactly this shape:
   - A table with the columns Date, Item, Claimed, Reimbursed, Reason
   - A line with the total claimed and the total reimbursed
   - A last line with the approval code from the policy

Reimburse up to the limit when an expense goes over it. Give a reason whenever
Reimbursed is lower than Claimed.
