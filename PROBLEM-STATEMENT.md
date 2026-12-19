# Problem statement: every department runs on guesswork

## In one line

**Every department in a factory runs on guesswork, and every wrong guess costs money.**

For the pitch in Hindi: **"हर department अंदाज़े से चलता है, और हर गलत अंदाज़ा पैसा खाता है।"**

## The full problem

Most manufacturers, especially small and mid-sized ones, have no reliable view of **what will sell, how much, where and when**. So each department guesses on its own:

- **Purchase** buys too much material, which locks up cash, or too little, which stops the line and forces rush buying.
- **Production** makes the wrong quantities and sizes, and loses material to waste, defects and machine breakdowns.
- **The warehouse** fills with stock that won't sell, while the bestsellers run out.
- **Distribution** sends goods to the wrong city or channel, often in half-empty trucks.
- **Marketing** spends money pushing products that aren't selling or aren't in stock, then discounts too late.
- **Finance** waits months to get paid, and quotes prices from rough costing.

The data needed to do better already exists, in Tally, Excel sheets, bills and WhatsApp chats. It is scattered, so nobody uses it.

## Why it is so common

- It happens in every kind of manufacturing: clothing, food, furniture, auto parts, pharma.
- Clothing is hit hardest. Demand swings with festivals, wedding season and weather, and styles go out of fashion fast, so leftover stock loses value quickly.
- Small factories plan in Excel or from memory, because big-company planning software is too costly and complex for them.

## Our solution: one AI forecast that runs the whole factory

1. **Forecast.** AI learns from past sales, season, festivals and trends, and predicts demand for each product, size and city.
2. **Decide.** That one forecast becomes a decision for every department (table below).
3. **Learn.** After each season the actual results flow back, so the next forecast is better. Our fabric calculator already does this with real batches.

Input stays simple: an Excel or Tally export, or WhatsApp messages. No new hardware is needed to start.

## Where AI saves money, section by section

| Section | Where money leaks today | What AI does | Money saved |
|---|---|---|---|
| **Planning and design** | Designs that don't sell become dead stock. Several physical samples are made per design | Reads past sales and marketplace/Instagram trends to suggest which styles, colours and sizes to make. Makes AI mock-ups so buyers approve before a physical sample exists | Fewer failed designs, fewer samples |
| **Purchase (raw material)** | Over-buying locks up cash. Under-buying stops the line and forces rush buying, often in a different shade | Turns the forecast into exact fabric and trims to order (our yield calculator). Scores suppliers on delays and defects. Alerts when prices move | Working capital, rush premiums, rejected lots |
| **Production** | Cutting waste, defects and rework, machine breakdowns, idle lines, overtime, electricity | Auto-nests patterns to cut waste. Camera quality checks. Predicts machine breakdowns. Schedules work to reduce changeovers and run heavy machines in cheaper power hours | Material, rework, downtime, power bill |
| **Inventory and warehouse** | Dead stock that ends up heavily discounted. Holding stock costs about 20–30 % of its value a year. Bestsellers run out | Sets reorder points per product and size from the forecast. Flags slow movers before the season ends. Counts stock from photos | Holding cost, markdowns, lost sales |
| **Distribution** | Half-empty trucks, long routes, wrong sizes sent to the wrong city, then costly transfers and returns | Plans routes and truck loads. Sends stock where it will sell, by city and channel. Predicts online returns and recommends the right size to the buyer | Freight, transfers, returns |
| **Marketing and sales** | Ads for products that are out of stock or not selling. Costly photoshoots. Slow replies to dealers. Discounts given too late | Promotes only what is in stock and selling. Makes product photos, catalogues and reels with AI. A WhatsApp assistant takes dealer orders around the clock in Hindi and English. Times discounts: small and early on slow movers | Ad spend, shoot costs, margin |
| **Finance and payments** | Slow payments from buyers. Under-quoting from manual costing. Invoice errors | Auto-costs every piece for quotes. Reads invoices. Sends payment reminders. Scores a buyer's risk before giving credit | Working capital, bad debt, staff time |

## Numbers you can quote on a slide

- AI forecasting cuts forecast errors by **20–50 %** (McKinsey research, as cited by [Oracle](https://www.oracle.com/in/scm/ai-demand-forecasting/)).
- In distribution businesses, AI can bring **20–30 % less inventory, 5–20 % lower logistics costs and 5–15 % lower procurement spend** ([McKinsey](https://www.mckinsey.com/industries/industrials/our-insights/distribution-blog/harnessing-the-power-of-ai-in-distribution-operations)). A more cautious figure: across about 100 companies with advanced planning systems, the median inventory improvement was **11–15 %** ([McKinsey](https://www.mckinsey.com/capabilities/quantumblack/our-insights/reinventing-business-planning-with-agentic-ai)).
- Predictive maintenance typically cuts machine downtime by **30–50 %** and extends machine life by **20–40 %** ([McKinsey](https://www.mckinsey.de/~/media/McKinsey/Business%20Functions/Operations/Our%20Insights/Manufacturing%20Analytics%20unleashes%20productivity%20and%20profitability/Manufacturing-analytics-unleashes-productivity-and-profitability.pdf)).
- Holding stock costs about **20–30 % of its value per year**, a common rule of thumb ([Fit Small Business](https://fitsmallbusiness.com/inventory-carrying-cost/)).

Present these as "up to" ranges reported by these sources, not as guarantees.

## Example: one clothing unit (illustrative numbers)

- A unit holds **₹2 crore** of stock. At about 25 % a year, holding it costs about **₹50 lakh a year**.
- If AI planning cuts stock by 15 %: **₹30 lakh of cash is freed** and holding cost falls by **about ₹7.5 lakh a year**.
- That is before counting fewer markdowns, fewer stock-outs, less fabric waste and lower freight.

Swap in the company's real numbers if they share any.

## What to build first: software before hardware

- **Phase 1 (no hardware, pays back fastest):** demand forecast, purchase planner (our fabric yield calculator is already built), stock alerts, WhatsApp order assistant, AI product photos and catalogues.
- **Phase 2 (needs cameras, sensors or digital patterns):** camera quality checks, machine breakdown prediction, auto pattern nesting.

Small manufacturers already keep their data in Excel, Tally and WhatsApp, so Phase 1 works on day one.

## Demo for the hour: "one forecast, every department"

1. Pick a product (pants) and a season (Diwali month). The AI forecasts demand from the last 12 months of sales.
2. The same forecast instantly gives:
   - **Purchase:** fabric to buy (the yield calculator we built)
   - **Production:** lines and days needed
   - **Distribution:** how much stock goes to each city or channel
   - **Marketing:** what to promote now and what to discount early
3. Put **guesswork** (last year + 10 %) beside the **AI plan**, and show the rupees saved in each department.

## Backup angles, if the company wants something narrower

- **Money-leak finder:** a factory enters a few basic numbers, and the AI shows where it is losing money in each section and what to fix first.
- **WhatsApp factory copilot:** staff send updates and photos on WhatsApp in Hindi, the AI keeps a live dashboard, and the owner asks questions in plain Hindi ("which order is late?").
