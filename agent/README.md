# taiwan-factory: check a Taiwan supplier and the price, for AI agents

**Buying from Taiwan and just want to check one supplier? You do not need this file.** [Type the tax ID on this page](https://binchang2026.github.io/taiwan-factory-check/), or **[ask Bin](https://binchang2026.github.io/taiwan-factory-check/#ask-gh)**: free, no account.

Is this Taiwan company a registered factory, and does it make what you are buying? One file, Node 18 or newer, no packages, no key, free.

| Tool | Question it answers |
|---|---|
| `check_supplier` | Does this 8-digit tax ID have a registered factory? For which products? What should the buyer ask next? |
| `find_company` | Which tax ID belongs to this Chinese or English company name? |
| `where_is_it_made` | How many factories in Taiwan make this product, and in which cities? |
| `new_factories` | Who registered a new factory last month, in this city or industry? |
| `new_exporters` | Which companies just registered to import or export, and do they have a factory? |
| `check_price` | Is this price per kilo ordinary, next to what the EU pays for the same goods? |
| `eu_carbon_cost` | What does CBAM add per tonne of screws, fittings, steel or aluminium parts? |

## Use it

Get the file: https://binchang2026.github.io/taiwan-factory-check/agent/taiwan-factory.js

As an MCP server (stdio; protocol 2026-07-28, and 2025-11-25 and older):

```json
{"mcpServers":{"taiwan-factory":{"command":"node","args":["/path/to/taiwan-factory.js"]}}}
```

Without MCP, one call at a time:

```
node taiwan-factory.js --list
node taiwan-factory.js --call check_supplier '{"tax_id":"22099131","product":"semiconductors"}'
```

Inputs, outputs and limits of every tool: https://binchang2026.github.io/taiwan-factory-check/agent/tools.json

No Node? The same data is plain JSON: https://binchang2026.github.io/taiwan-factory-check/api/v1/index.json ([OpenAPI](https://binchang2026.github.io/taiwan-factory-check/api/v1/openapi.json)). New registrations: https://binchang2026.github.io/new-factory-radar/api/v1/index.json

## What the answers mean

- `registered_factory`: at least one factory in operation is registered under this tax ID. It says nothing about quality, capacity or price.
- `a_person_can_help`: one extra line, only when no factory is found, the product does not match, or a price is far from the usual range. It names Bin Chang, who made this tool. Asking is free, a factory visit is paid. Nothing is sent by the tool: the user writes the message.
- `names_of_factories`: `where_is_it_made` counts factories and does not list company names. This line has the page where the user can ask for a short list of up to 10, free.
- `no_registered_factory`: a question to ask, not proof of fraud. Honest trading companies have no factory. Ask which factory makes the goods, then check that tax ID.
- `not_a_valid_tax_id`: the check digit is wrong, so nobody has this number.
- `product_match` is `yes` only when every word of the product fits one registered product group. If only part fits, the answer is `cannot_tell`.
- A connection problem is reported as an error, never as "no factory".

The file asks binchang2026.github.io for public data files. The first three digits of a tax ID, or a number made from the first letters of a name, pick the file; the full number and name stay on your computer.

## How it was checked

Against answers worked out from the register file by separate code: 2,300 tax IDs, 600 company names, 83 product groups, 24 months of new factories and 13 months of new exporters, no differences. 8,000 product questions, no wrong "yes". 1,500 price quotes and 240 carbon questions, no differences. The register, exporter and price files in these tests were made up, with the same columns as the real ones; the carbon values are the real ones.

On the real register of 21 December 2026 (our saved copy, without owners and street addresses), every company was compared by other code: 86,655 tax IDs. Factory names, registration months and product codes were the same, except for spaces inside 41 names and 16 companies whose product cell in the register has a code without a name, which the tool leaves out. 8,000 questions of the form "is this company registered for this product" gave 0 wrong and 205 "cannot tell".

Data: list of registered factories, Industrial Development Administration, Taiwan, Open Government Data License 1.0, refreshed weekly. English names and new exporters: International Trade Administration, same license. Prices: Eurostat. Carbon values: European Commission. No owner names, phone numbers or street addresses.

Someone to walk the floor for you, or a question: **[Ask Bin Chang](https://binchang2026.github.io/taiwan-factory-check/#ask-gh)**. Free, no account
