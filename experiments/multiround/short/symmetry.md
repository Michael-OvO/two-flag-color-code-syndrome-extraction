# Two counts from a path with two extra edges

For the 954 placements with nonempty flag windows, the reversal changes
915 toll tables. The largest increase over the bare toll is zero for 44
placements, one for 421 and two for 489. Both counts follow from the
same path description. Neither uses the valid-schedule lists.

Use the notation of [T3](../../../report/proof/04_symmetry.tex) and
[T8](../../../report/proof/07_structure.tex). Put the twelve events on
a path and join the two occurrences of each flag by an extra edge.
Write the eight data bits in time order. Assign bits to the flag events
and count edges whose endpoints differ. By T8(c), the toll minimizes
this count plus the bit at the first event. For the reversed schedule
on the same data pattern, add the last bit instead.

## When the whole table survives reversal

Minimize just the common edge count. Adding an endpoint bit raises the
minimum by one exactly if that bit is one in **every** minimizer.
Thus we only need to compare the two ends.

If the end events are the same flag, any minimizing assignment with
different end bits can make them equal in either direction. Losing
the disagreement on the flag edge pays for any new disagreement on the
path. This gives $\binom92=36$ placements, one for each choice of
two distinct gaps for the other flag.

In all other cases, every cut separating data events must have an
open flag for the tables to agree. Indeed, a cut with no open flag
produces a proper nonempty suffix at cost one. In reverse time that
pattern starts at one and ends at zero, requiring at least two changes
from the initial zero. Thus there is a flag in each end gap. Since
the end flags differ, their order has to be $1,2,1,2$ in gaps
$0,a,b,8$, with $a\le b$. The order $1,1,2,2$ would leave a cut
between the two flag pairs with data on either side.

* If $b\le6$, the pattern $11111110$ costs two in reverse. Cut after
  the first reversed data event and correct flag 2. Forward, cost
  two would require exactly two path changes including the initial
  bit, and no flag disagreements. The third flag event, between ones,
  must then be one. The fourth, after the zero, must be zero.
  The first two flag events would therefore read $1,0$ before the
  last of the seven ones, requiring extra changes. Reversal excludes
  $a\ge2$ as well.
* For $(a,b)=(1,7)$ the pattern $10000010$ costs four forward and
  three backward. Giving flags 1 and 2 bits one and zero, respectively,
  attains the two bare costs.
* For $(0,8)$ the two ends have identical neighbors.
* For $(0,7)$ the third flag event lies between the final two data
  bits. If these agree, they force this event to their value, so
  the end bits see the same two neighboring values. If they differ,
  the third flag event can copy the first for a fixed cost of one.
  The remaining minimum is attained by setting all flag events to
  a common bit minimizing its disagreements with the first and last
  data bits. Indeed the path from the first data bit through the
  second and fourth flag events to the last data bit must pay at
  least their difference. Both end bits can thus be zero unless
  both data bits are one, in which case both ends are forced to one.
  Reversal covers $(1,8)$.

This leaves $36+3=39$ equal and $954-39=915$ unequal tables.

## The largest extra toll

Number the gaps $0,\dots,8$ by the number of preceding data events.
Call a gap constant when its bounding data bits agree. Use an initial
zero, and regard gap 8 as constant with the last bit. To attain
the bare number of path changes, events in a constant gap must copy
its bit and every other gap must have exactly one change. Copying the
preceding bit at every flag event always attains this path minimum,
leaving at most two flag disagreements.

**No increase.** Each flag must span a single data event. Otherwise
choose data bits with just one change strictly inside its window.
The two constant end gaps would force opposite bits on this flag.
A single-event flag can copy its enclosed bit unless two such flags
cover consecutive events and their windows cross. Then the reversed
order in their shared gap prevents the assignment when the only
change occurs there. Thus distinct enclosed data events allow one
order and coincident events allow two. This gives $\binom82+2\cdot8=44$.

**Increase by two.** Both flags must disagree for every assignment
attaining the minimum number of path changes. Consequently every
occupied gap must be constant. In a changing gap, either value is
possible at any one event by moving the change, so its flag could
be made to agree. Each window therefore needs a gap with no flag
event strictly between its endpoints.

Conversely, put a single change in such a gap common to both
windows, or one in each if no such gap is common. This forces
both flags to disagree at minimum path cost. Any excess path cost
in gaps 0 through 7 is even since the endpoint bits are fixed.
One extra change in gap 8 can repair both disagreements precisely
when both flags end there, so exclude that case.

Count the remaining possibilities by the number of occupied gaps.

| Occupied gaps | Relation or shared gap | Number |
|---|---|---:|
| Four | Disjoint | $\binom74=35$ |
| Four | Nested | $\binom84=70$ |
| Four | Crossing | $\binom94-2\binom72+6=90$ |
| Three | First | $2\binom83=112$ |
| Three | Middle | $2\binom73=70$ |
| Three | Last | $2\binom73=70$ |
| Two | Both | $2\binom72=42$ |

For each prescribed separation, remove one intervening empty gap
before choosing occupied gaps. Disjoint windows need two separations,
nested windows only the inner one. For crossing windows, remove choices
where the first or last three gaps are consecutive, then restore the
six choices of four consecutive gaps counted twice. Sharing the
first, middle or last gap requires one, two or one separations,
respectively. Sharing the last gap also excludes gap 8. When two gaps
are occupied, exclude gap 8 and require a separation. A shared gap
allows two orders, with the first flag fixed by canonical form.

This gives 489 placements with maximum increase two. The remaining
$954-44-489=421$ have maximum increase one.

## Independent enumeration

The original scripts [reversal.py](../../../proof/checks/reversal.py)
and [boundary_kernel.py](../../../proof/checks/boundary_kernel.py)
compare the actual tables over the 954 placements and all 256
patterns. The second script reports the distribution as a note.
