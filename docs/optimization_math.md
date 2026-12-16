# Optimization Mathematics — Google OR-Tools CP-SAT Formulation

## 1. Decision Variables & Discretization

Let the planning horizon for maintenance date $D$ in `Asia/Kolkata` (`+05:30`) be $[H_{\text{start}}, H_{\text{end}}] = [0, 1440]$ minutes (00:00–24:00 IST), discretized at candidate step $\Delta = 15$ minutes.

For a requested maintenance duration $L$ (minutes), the set of candidate start minutes is:
$$S = \{ s \in [H_{\text{start}}, H_{\text{end}} - L] \mid (s - H_{\text{start}}) \bmod \Delta = 0 \}$$

For each candidate $i \in \{1, \dots, |S|\}$ representing block window $W_i = [s_i, s_i + L]$, we define a binary CP-SAT decision variable:
$$x_i \in \{0, 1\}$$

## 2. Effective Protected Interval & Midnight Projection

With pre-maintenance clearance buffer $B_{\text{pre}}$ and post-maintenance clearance buffer $B_{\text{post}}$, selecting candidate $i$ requires track protection over:
$$P_i = [s_i - B_{\text{pre}}, \; s_i + L + B_{\text{post}}]$$

Every occupancy interval $[o_{\text{start}}, o_{\text{end}}]$ whose timestamps intersect $[D_{\text{00:00}} - B_{\text{post}}, \; D_{\text{24:00}} + B_{\text{pre}}]$ is projected into minutes relative to $D_{\text{00:00}}$. Thus, overnight movements crossing midnight (`23:50` on $D-1$ to `00:15` on $D$, or `23:45` on $D$ to `00:10` on $D+1$) are represented seamlessly on the same timeline.

## 3. Hard Constraints

1. **Occupancy Completeness Check**: If any movement assigned to target Track A (or a shared resource affecting Track A) on date $D$ lacks valid occupancy intervals, feasibility cannot be established and all candidates are rejected (`MISSING_OCCUPANCY_DATA`).
2. **Track A Occupancy & Clearance Buffer Non-Overlap**: For every Track A occupancy interval $O_k = [o_k^{\text{start}}, o_k^{\text{end}}]$, if $P_i \cap O_k \neq \emptyset$, then $x_i = 0$ (unless explicitly divertible under Rule 5).
3. **Shared Infrastructure Conflict**: Track B occupancies do **not** constrain Track A unless tagged with a verified shared resource (`occupancy_type = SHARED_CROSSOVER` or `shared_resource_id` conflict). Any overlap between $P_i$ and a shared-resource interval forces $x_i = 0$.
4. **Planning Horizon & Duration**: Candidates must satisfy $s_i \ge H_{\text{start}}$ and $s_i + L \le H_{\text{end}}$.
5. **Explicit Diversion Gate**: Automatic Track A $\rightarrow$ Track B diversion is disabled ($0$). A Track A occupancy may be diverted to Track B only when **all five** flags are `True` (`allow_diversion`, `infrastructure_verified`, `capacity_verified`, `direction_compatible`, `operating_permission`), the movement does not involve a shared crossover, and Track B has zero overlapping occupancy during $[o_k^{\text{start}}, o_k^{\text{end}}]$.
6. **Single-Slot Selection per Solve Pass**:
   $$\sum_{i=1}^{|S|} x_i = 1$$

## 4. Soft Objective (Disruption Score)

For each feasible candidate $i$, we minimize the transparent disruption score (scaled to integer hundredths for CP-SAT):

$$\text{DisruptionScore}(i) = \sum_{m \in \text{TargetTrackMovements}} \Big( w_{\text{priority}}(m) \cdot \text{Impact}(m, W_i) \cdot \alpha_{\text{prox}} \Big) + C_{\text{peak}}(W_i) + C_{\text{shared}}(W_i) + C_{\text{midnight}}(W_i) + C_{\text{divert}}(W_i)$$

Where:
- **Proximity Impact**: Let $g(m, W_i)$ be the minute gap between movement $m$'s occupancy and $[s_i, s_i + L]$, and $B$ be the adjacent clearance buffer ($B_{\text{pre}}$ or $B_{\text{post}}$). For movements within $W_{\text{prox}} = 60$ min beyond the buffer ($g < B + W_{\text{prox}}$):
  $$\text{Impact}(m, W_i) = \frac{(B + W_{\text{prox}}) - g(m, W_i)}{W_{\text{prox}}} \in (0, 1]$$
  and $\alpha_{\text{prox}} = 1.5$.
- **Daytime Peak Penalty** $C_{\text{peak}}$: $+25.0$ if $W_i$ overlaps configured peak hours (`07–10`, `17–20` IST).
- **Shared Resource Near Penalty** $C_{\text{shared}}$: $+12.0$ per shared-resource movement within $B + 60$ minutes of $W_i$.
- **Midnight Boundary Penalty** $C_{\text{midnight}}$: $+5.0$ if $s_i = 0$ or $s_i + L = 1440$.
- **Diversion Penalty** $C_{\text{divert}}$: $4.0 \cdot w_{\text{priority}}(m) + 20.0$ per explicitly diverted movement.

## 5. Selecting Top Three Distinct Windows

Pass 1 solves CP-SAT iteratively up to 3 times while adding non-overlap cuts ($W_{\text{new}} \cap W_{\text{chosen}} = \emptyset$) to surface diverse time-of-day alternatives. If fewer than 3 non-overlapping clusters exist, Pass 2 relaxes non-overlap while excluding previously selected indices ($x_{i^*} = 0$). Final recommendations are sorted ascending by `(disruption_score, start_minute)`. If zero candidates are feasible, CP-SAT reports `INFEASIBLE` and zero recommendations are returned.
