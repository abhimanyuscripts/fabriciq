# FabricIQ: AI planning and automation for garment factories

**Pitch in one line:** Before you buy a single metre of cloth, FabricIQ tells you how many pants (or shirts, kurtas…) it will really make, after cutting waste, defects, shrinkage and rejections. It then gets more accurate with every batch your factory runs.

---

## 1. The company's problem (from the brief)

A clothing manufacturer buys fabric in bulk. A pant "needs about 2 m", but the real output is always lower, because fabric gets lost at every step:

| Where fabric is lost | Typical loss | Why it happens |
|---|---|---|
| Roll ends / joins | 0.3–1 m per roll | Unusable start and end of every roll, splices |
| Weaving / dyeing defects | 1–4 % | Holes, stains, slubs, shade bands get cut out |
| Shrinkage | 2–5 % | Fabric shrinks after washing or steaming |
| Cutting waste (marker efficiency) | 15–25 % | Gaps between pattern pieces on the cutting table |
| Sewing rejection | 1–3 % | Pieces spoiled while stitching |

Because nobody calculates this up front, factories either **over-buy** (money stuck in leftover fabric) or **under-buy** (the order stops mid-production while they wait for more fabric, often in a different shade).

## 2. What we build in the hour: Fabric Yield Estimator (working prototype)

`index.html` in this folder: open it in any browser, no internet or API key needed.

**Inputs:** garment type, number of rolls × metres per roll, fabric width (36/44/58/60 inch), price per metre, fabric per piece, size ratio (S:M:L:XL:XXL), shrinkage %, defect %, roll-end loss, cutting efficiency %, sewing rejection %.

**Outputs:**
- **How many finished pieces** you will get, with a likely range
- Pieces per size, following the size ratio
- Where every metre goes: in the garments, cutting waste, defects, shrinkage, roll ends, leftover
- Thread cones and trims (buttons, zippers, rivets, labels) needed
- Fabric cost per finished piece
- **Reverse planner:** "I need 1,000 pants, so how much fabric do I order?"
- **AI learning from past batches:** enter what a real batch actually produced. The app learns your factory's own correction factor for each garment, so every new estimate is "AI-adjusted".

### The formula (say this in the demo)

```
usable fabric  = total − roll-end loss − defects − shrinkage
fabric/piece   = base consumption × (58 ÷ fabric width) × size factor ÷ cutting efficiency
pieces cut     = usable fabric ÷ fabric/piece   (filled set by set, following the size ratio)
good pieces    = pieces cut × (1 − rejection %)
AI estimate    = good pieces × factory factor (actual ÷ predicted, averaged over past batches)
```

Size factors: S 0.92 · M 1.00 · L 1.08 · XL 1.16 · XXL 1.25. Base consumption is for size M on 58″ fabric. These defaults are typical industry figures, and every one can be edited.

## 3. Full automation roadmap for the factory (the "vision" part of the pitch)

| # | Existing problem | AI / automation fix | Benefit |
|---|---|---|---|
| 1 | Wrong fabric quantity ordered | **Yield estimator + reverse planner** (built today) | No over-buying, no mid-order stoppage |
| 2 | 15–25 % fabric lost between pattern pieces | **Auto marker making / nesting**: an algorithm arranges pattern pieces on the fabric with the least gap (what CAD tools like Gerber AccuMark and Lectra do) | 3–8 % fabric saved |
| 3 | Defects found only after cutting or stitching | **Camera + computer vision on the fabric inspection table** that auto-marks holes and stains and grades rolls (4-point system) | Bad fabric removed before cutting |
| 4 | Shade difference between rolls shows in one garment | **Colour-sensor / photo shade grouping**: rolls of the same shade are cut together | Fewer shade rejections |
| 5 | Thread, buttons, zippers run out mid-order | **Auto bill of materials + stock alerts** generated from each order | Production never waits for trims |
| 6 | No idea where an order is on the floor | **QR code on every bundle**: scan at each machine for a live work-in-progress dashboard, with WhatsApp updates to the buyer | Real-time tracking |
| 7 | Unbalanced sewing lines, idle operators | **AI line balancing**: uses scan data and time per operation to suggest who sews what | Higher output per line |
| 8 | Stitching defects caught too late | **Vision QC at end of line** plus a defect heat-map per operator | Rework drops, training targeted |
| 9 | Guessing which sizes and styles to make | **Demand forecasting** from past orders and sales, which suggests the size ratio | Less dead stock |
| 10 | Sudden machine breakdowns | **Predictive maintenance** from vibration and power sensors on machines | Less downtime |
| 11 | Leftover fabric thrown away | **Leftover inventory**: AI suggests small products from cut pieces (bags, masks, kidswear) | Waste turned into revenue |
| 12 | Manual costing sheets | **Auto costing per piece**: fabric + trims + labour + overhead | Faster, accurate quotes |

### Workflow before vs after

**Before:** buy fabric on a guess → cut → find defects → run short → reorder (shade mismatch) → manual tracking on paper.
**After:** estimate yield and order exact metres → AI inspects rolls → auto nesting → QR-tracked production → vision QC → the system learns from the actual output.

## 4. 60-minute plan for 5 people

| Time | P1: Lead / presenter | P2: Frontend | P3: Domain + data | P4: Slides | P5: Demo + QA |
|---|---|---|---|---|---|
| 0–10 min | Read brief, confirm scope with team | Open `index.html`, get it running | Check default numbers (consumption, wastage) against what the company says | Start deck: title, problem slide | Write the demo story |
| 10–35 min | Write the pitch script | Adjust labels, brand, any extra garment the company cares about | Prepare 2–3 realistic test cases | Slides: solution, formula, roadmap table, before/after | Test every input and edge case, report bugs to P2 |
| 35–50 min | Rehearse with P5 | Final fixes | Fill the "past batches" with believable data | Screenshots of the app into the deck | Record a backup screen video of the demo |
| 50–60 min | Present | Drive the live demo | Answer technical questions | Run the slides | Backup if the live demo fails |

## 5. Demo script (2 minutes)

1. "A factory buys **20 rolls × 50 m = 1,000 m** of 44″ cotton for pants. Owner thinks: about 2 m per pant, so 500 pants."
2. Show the app: **about 400 good pants** (likely 380–418), plus where every metre went (the fabric roll picture): about 170 m lost to cutting alone.
3. Switch the width to 58″ and watch the count go up. Set cutting efficiency to 88 % (what auto-nesting can reach) and show how many extra pants that saves.
4. Reverse planner: "Buyer wants 1,000 pants: order 2,500 m (50 rolls)."
5. AI learning: add a real past batch, and the estimate adjusts to *this* factory.
6. Close with the roadmap: "This is module 1 of 12 for a fully modern factory."
