# Synthetic operational data

**Classification: synthetic.** Every row here was created for the Group 8 capstone. No row
describes a real company, person, price, stock level or contact: phone numbers use the
`000` block and emails use `example.com`. Each workbook has a `Data Notice` sheet and a
`Data Classification` column saying so.

| File                        | Contents                                                                                                                                                                                                                                                    |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `inventory.xlsx`            | Sheet `Inventory`: products `PRD-001` to `PRD-035` with stock, average daily demand, as-of date and a synthetic `Ramadan Demand Multiplier`. `PRD-026` to `PRD-035` (cold-chain food, Ramadan staples, OTC pharmacy, electronics) were added on 2026-12-11. |
| `suppliers.xlsx`            | Sheet `Suppliers`: 512 suppliers. The last 12 are in JAFZA, KIZAD, Khor Fakkan, Fujairah and Dubai South (DWC), for the new products.                                                                                                                       |
| `uae_port_alternatives.csv` | Planning assumptions for diverting a Jebel Ali shipment to Khalifa Port, Khor Fakkan, Fujairah or sea-air via DWC.                                                                                                                                          |

## Port alternative assumptions

`compare_port_alternatives` in `src/supplychain_copilot/tools/uae_benchmarks.py` reads
`uae_port_alternatives.csv`. For the planned Jebel Ali call:

`ETA = remaining transit + Jebel Ali delay + port dwell + inland transfer`

A diversion skips the Jebel Ali delay:

`ETA = max(0, remaining transit + extra transit days) + port dwell + inland transfer`

`extra cost (AED) = extra cost per TEU x TEU + air cost per kg x cargo weight`

The calendar-based corridor comparator reads the same file. It treats each
container as a 40-foot container (2 TEU), rounds fractional calendar-day legs
up to whole days, and adds one UAE working day for clearance. Sea-air pricing
requires the total cargo weight; it is omitted when that input is missing.

Ports marked `inside_strait_of_hormuz = yes` are unavailable when the strait is closed.
The day and cost values are illustrative, not quotations. Replace them with forwarder
quotes before any real decision.
