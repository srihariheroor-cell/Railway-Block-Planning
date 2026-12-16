# Prototype Assumptions & Limitations

## 1. Decision-Support Scope Only
- This software (`Prototype`) is an engineering decision-support tool for a college project.
- It is **not** an autonomous railway control system, interlocking interface, or electronic block authorization system.
- Final maintenance block sanctioning remains strictly with authorized Indian Railways operating, engineering, and signalling officials.

## 2. Synthetic & Estimated Data Limitations
- No official Indian Railways working timetable (WTT), Control Office Application (COA) feed, axle-counter telemetry, or Station Working Rules (SWR) diagram for Yelahanka (`YNK`) is connected.
- All trains (`SYN-101`–`SYN-117`), movements, physical track assignments, and occupancy intervals in `data/` are synthetic demonstration datasets clearly tagged `SIMULATED`, `ESTIMATED`, or `UNVERIFIED`.
- Public reference metadata (`Yelahanka Railway Station`, code `YNK`, Karnataka) is tagged `PUBLIC_REFERENCE`.

## 3. Physical Track & Direction Assumptions
- Yelahanka is modeled with a simplified double-line topology (`TRK_A`, `TRK_B`) where maintenance blocks target **Track A only**, and Track B continues normal operations.
- Physical track identifiers (`TRK_A`, `TRK_B`) are **not** equated to station platform numbers.
- Exact cardinal directions served by Track A vs. Track B are explicitly marked `UNVERIFIED_SYNTHETIC_DIR_A/B` and must not be assumed without official SWR verification.
- Track A $\rightarrow$ Track B train diversion is disabled by default and requires explicit confirmation of infrastructure, spare Track B capacity, signalling direction compatibility, and operating permission.

## 4. Occupancy Estimation Limitations
- Stopping trains use scheduled arrival/departure plus configurable approach (`5` min) and departure (`3` min) margins (`STOPPING_MODEL`).
- Passing trains use a separate configurable passage-duration model (`6` min, `PASSING_MODEL`), never the stopping model.
- Real-world delays, caution orders, shunting moves, and block-section clearing times are not dynamically ingested unless explicitly added to the input tables.
- Incomplete or missing occupancy records are **never** treated as empty track; they force an `INFEASIBLE / MISSING_OCCUPANCY_DATA` status until verified.

## 5. Priority Weights & Disruption Penalties
- Category weights (`RAJDHANI_EXPRESS: 10`, `SUPERFAST_EXPRESS: 9`, `EXPRESS: 7`, `PASSENGER_MEMU: 4`, `FREIGHT: 3`, `MAINTENANCE_SPECIAL: 2`) and operational penalties in `data/assumptions.json` are prototype demonstration weights, not official Indian Railways priority rules.
