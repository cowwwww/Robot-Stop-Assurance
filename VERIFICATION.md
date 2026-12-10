# Verification argument and coverage

**Claim under test:** Given a running digital controller and a sampled stop request, the transmitter produces a complete zero command within the campaign budget and continues to command zero until the next observed packet. This is a regression contract for the pinned configuration. It carries no claim about a safe speed, physical clearance or legally sufficient response time.

| Requirement | Stimulus and independent observation | Remaining gap |
| --- | --- | --- |
| Start stopped and retain stop until released | Clock-by-clock latch truth table plus wire monitor before the first release | Clock and power integrity, metastability |
| Stop wins over concurrent release | All eight binary input combinations from both known initial states; priority mutant | Analogue timing and upstream event decoding |
| Bound request-to-command delay | One-clock stop pulse during idle or at nine selected offsets after a packet begins. Reconstruct newline-delimited 8N1 frames from TX alone. Require a complete dual-wheel zero within 250,000 clocks (5 ms at 50 MHz). | Unsampled phase offsets, other clocks, baud rates and payload configurations |
| Preserve stop at the chassis interface | Require a further complete dual-zero packet after the first zero with no release. Require a valid moving packet beforehand. | Arbitrarily long holds, receiver buffering and motor-driver behaviour |
| Challenge the oracle | Alter stop retention, one wheel's command formatting and prompt scheduling separately in temporary copies. Accept only a named behavioural failure. A failed build earns no detection credit. | Mutation results cover the chosen faults only |

### Experiment design

Motion direction changes the length of the ASCII packet. Reverse motion needs minus signs and a stationary wheel needs fewer digits. Crossing four command profiles with ten timing conditions tests this dependency directly. The decoder timestamps the **last simulated clock of the newline's stop bit**. Its only DUT observation is TX. In contrast, the reference bench also compares transport completion with the board meter.

Offset −1 is an idle request 16 clocks after the preceding moving packet finishes. Non-negative offsets are measured from the detected start edge of the next packet; the request is applied on clock `offset + 1`. Offsets bracket the first UART bit and byte boundaries and include two later payload positions. The labels describe requests scheduled from the wire and do not rely on private serializer state.

The 5 ms budget is a project regression target chosen to expose a missed immediate send well before the nominal 20 ms periodic send. A transport regression threshold becomes a physical acceptance criterion only after separate system requirements and physical validation. Repeated deterministic simulations do not give a statistical reliability estimate.

### Reading the evidence

- `cycles / 50000` gives request-to-zero latency in milliseconds.
- `inflight_completions` counts non-zero packets finishing between the trigger and first complete zero command. Use the wire timing to distinguish a packet already being transmitted from a later restart.
- `faults` records the stimulus and first observed violated property. One defect may violate additional properties after the monitor stops.
- Re-run the pinned inputs on a new host and compare scenario identities, clock counts and fault outcomes. Simulator version strings can differ.

[Wire probe](campaign/wire_probe.cpp) · [Stimulus and mutation definitions](campaign.py) · [Machine-readable evidence](evidence/campaign.json)
