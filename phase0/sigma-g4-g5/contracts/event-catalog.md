# Event Catalog Draft (G5) — Phase 0

Real-time events (Socket.IO assumed — Revision 7 se confirm). Har event ke saath
`tenant_id`, `event_id`, `occurred_at` (server time) lazmi.
Payload filtering sakht hai: har role ko sirf us ka hissa.

## Filtering rules
- Kitchen ko price / payment / guest contact NAHI jata.
- Guest ko sirf apne table session ke events; doosri table ka kuch nahi.
- Counter ko payment/bill fields milte hain; kitchen station queue nahi.
- Manager/owner ko sab (audit ke liye), lekin guest device token kabhi nahi.

## Events
| Event | Payload fields | Kis ko |
|---|---|---|
| `order.created` | order_id, table_number, items[{item_id,name,qty,note,station}], placed_at | kitchen (station-wise), counter |
| `order.confirmation_pending` | order_id, table_number, expires_at | waiter, counter, manager |
| `order.confirmed` | order_id, confirmed_by_role | guest (apna session), kitchen, counter |
| `order.rejected` | order_id, reason_code | guest (apna session), counter |
| `order.expired` | order_id | guest (apna session), counter |
| `order.item_status_changed` | order_id, item_id, from_status, to_status, station | guest (apna session), kitchen, counter |
| `order.ready` | order_id, table_number, item_ids | waiter, guest (apna session) |
| `order.served` | order_id, table_number | counter, guest (apna session) |
| `menu.item_sold_out` | menu_item_id, station | guest (menu), kitchen, counter |
| `menu.item_available` | menu_item_id, station | guest (menu), kitchen, counter |
| `bill.updated` | bill_id, table_session_id, total_paisa, paid_paisa, status | counter, guest (apna session, sirf total/status) |
| `bill.split_created` | bill_id, splits[{split_id, amount_paisa, status}] | counter |
| `payment.recorded` | bill_id, amount_paisa, method, status (RECORDED/PROVISIONAL) | counter, manager |
| `waiter.called` | table_number, called_at | waiter, counter |
| `session.closed` | table_session_id, table_number | guest (apna session), counter |

## Notes / assumptions
- Event naam aur payload final nahi — Revision 7 section (L.5 real-time?) se confirm.
- `order.status` event alag nahi: order status item statuses se derive hota hai
  (TASK 002 finding); guest ko derived status `order.item_status_changed` ke
  saath `derived_order_status` field mein bhejna ASSUMPTION hai, confirm karna hai.
- Offline sync events Phase 0 scope se bahar hain (sirf contract note).
