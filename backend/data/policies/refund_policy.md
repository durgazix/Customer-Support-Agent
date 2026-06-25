# Master Refund Policy Index

## Policy ID: POL-MASTER-000

This document is the central index for all refund-related policies. Agents **must retrieve relevant policy documents from ChromaDB** before making any decision.

## Core Refund Rules (Quick Reference)

| Rule # | Rule | Policy Document |
|--------|------|-----------------|
| 1 | Refund allowed within 15 days | refund_window_policy.md |
| 2 | Damaged products eligible | damaged_product_policy.md |
| 3 | Wrong product eligible | wrong_product_policy.md |
| 4 | Defective products eligible | defective_product_policy.md |
| 5 | Digital products not refundable | digital_products_policy.md |
| 6 | Changed mind requests denied | changed_mind_policy.md |
| 7 | Premium customers get 5 extra days | premium_membership_policy.md |
| 8 | Evidence required for damage claims | evidence_requirements_policy.md |
| 9 | Missing item claims need order verification | missing_item_policy.md |

## All Policy Documents (20)

1. refund_policy.md — Master index and overview
2. return_policy.md — Physical return conditions
3. shipping_policy.md — Delivery and shipping damage
4. warranty_policy.md — Manufacturer warranty claims
5. customer_support_sop.md — Agent handling procedures
6. damaged_product_policy.md — Damage claims and evidence
7. wrong_product_policy.md — SKU mismatch handling
8. missing_item_policy.md — Missing item verification
9. defective_product_policy.md — Malfunction and defects
10. late_delivery_policy.md — Delivery delay compensation
11. changed_mind_policy.md — Buyer's remorse (denied)
12. digital_products_policy.md — Non-refundable digital goods
13. premium_membership_policy.md — Premium tier benefits
14. evidence_requirements_policy.md — Proof upload matrix
15. refund_window_policy.md — Window calculation rules
16. partial_refund_policy.md — Partial refund scenarios
17. fraud_prevention_policy.md — Abuse detection
18. exchange_policy.md — Product exchange options
19. store_credit_policy.md — Credit alternatives
20. escalation_policy.md — Disputes and appeals
21. order_cancellation_policy.md — Pre/post dispatch cancel
22. international_orders_policy.md — Cross-border orders
23. payment_processing_policy.md — Refund payment timelines
24. subscription_refund_policy.md — Recurring billing
25. price_match_policy.md — Price drop protection

## Decision Workflow
1. Lookup customer and order in CRM
2. Retrieve applicable policies from vector database
3. Apply rules in order: window → product type → reason → evidence
4. Log every reasoning step
5. Generate customer-facing explanation with policy citations

## Modifiable Rules
Administrators can adjust refund window via environment variables:
- `REFUND_WINDOW_DAYS=15`
- `PREMIUM_EXTRA_DAYS=5`
