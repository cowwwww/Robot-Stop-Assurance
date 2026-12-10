# Incident review · Boundary overrun at a robot demonstration

**Case RA-01 · Hypothetical near miss · New South Wales workplace scenario**

A demonstrator reports that a camera-guided robot continued beyond a marked stopping area after a stop card was presented. Assume no contact or injury. The account is a constructed investigation exercise. No site, person, physical run or actual incident is identified.

**Disposition:** Keep the physical demonstration on hold under these assumed facts. The digital replay supports a narrow finding about issuing a stop command. A release decision would also require evidence of cue recognition, delivery to the chassis and motion to rest within the available clearance.

## Reconstruct the event

| Event | Evidence available | What would establish it in a field investigation? |
| --- | --- | --- |
| The cue becomes visible to the camera | Scenario assumption | Original frames, camera settings, cue position, light level and a time reference |
| The FPGA accepts a stop request | Injected digital event in simulation | Capture of the decoded event and clock, alongside the camera trace |
| The stop latch holds and the transmitter finishes a zero command | Latch checks and decoded simulated serial bits | Board capture of the latch and TX, plus the exact loaded bitstream and build record |
| The motor controller accepts the command | Open | Chassis-side receipt or controller log aligned to TX |
| Wheels slow and the chassis comes to rest | Open | Synchronized wheel or video tracking, calibrated distance scale, initial speed, surface and payload |

The serial test starts at row two and ends at row three. Measuring that interval more precisely cannot establish the duration of the other intervals. A witness seeing a stop card also cannot establish what pixels reached the camera.

## Competing explanations

1. **Late recognition.** If the card entered view early but the decoded request appeared late, inspect exposure, framing and cue classification. A frame-aligned request would weaken this explanation.
2. **Command delayed or lost.** Compare the timestamps of the request, final serial bit and chassis receipt. An in-flight packet can affect transmission time. A complete zero packet at the FPGA pin alone leaves receiver behaviour open.
3. **Mechanical stopping distance.** If receipt was prompt but travel continued, compare measured speed and deceleration with the available clearance. A zero command can precede physical rest.
4. **Unintended restart.** Inspect release events between the first stop request and final rest. The tested latch deliberately accepts a release on a later clock when reset and stop are both low. A release trace and the subsequent motor commands would distinguish restart from coasting.

## Responsibility and legal context

For a demonstration within a NSW workplace, first identify who conducted the undertaking, who controlled the venue and equipment, and who could change or stop the activity. Section 19 of the *Work Health and Safety Act 2011 (NSW)* places the primary duty on a person conducting a business or undertaking, subject to the statutory scope and the reasonably practicable standard. The likelihood and severity of harm, available knowledge, and suitable controls matter to that assessment. [SafeWork NSW · primary duty](https://www.safework.nsw.gov.au/legal-obligations/employer-business-obligations/primary-duty-of-care) · [Reasonably practicable](https://www.safework.nsw.gov.au/legal-obligations/employer-business-obligations/reasonably-practicable)

| Investigation owner | Decision or record to examine | Evidence needed before attributing responsibility |
| --- | --- | --- |
| Demonstration organiser or host | Who selected the route, clearance and public access controls? | Venue plan, hazard review, briefing, authority to suspend the run and who actually exercised control |
| System integrator | What behaviour was promised when a cue was missed, a packet was delayed or release arrived? | Requirements, firmware identity, verification scope, known limitations and handover records |
| Operator or supervisor | What did the operator observe, and which independent stop means were available? | Instructions, training, contemporaneous account, control access and synchronized logs |

These are evidence-collection roles. One party may hold several roles, and workplace duties can overlap. Worker obligations depend on actual status and circumstances. The simulated event supplies neither evidence of breach nor a causal link to injury. Civil liability would require a separate factual and legal assessment. [SafeWork NSW · worker obligations](https://www.safework.nsw.gov.au/legal-obligations/worker-obligations)

## Corrective actions and closure criteria

- **Integrator:** Record perception, stop request, UART completion and chassis receipt on an aligned timeline. Archive firmware identity, raw traces and calibration alongside derived measurements.
- **Test lead:** Define the operating envelope and maximum permitted travel before testing. In a controlled area with independent isolation, measure cue-to-rest distance across the intended speeds, loads, lighting and surfaces. Record worst observed travel and measurement uncertainty.
- **Host:** Keep spectators outside the test envelope. Review whether the available clearance covers measured travel, uncertainty and a documented margin. Record the reviewer, date and operating limits before authorising a physical demonstration.
- **Reopen the review** when firmware, chassis, speed limits or the site change. Record which evidence still applies and repeat affected checks.

**Finding:** The command path can be examined reproducibly. The cause of the hypothetical overrun and legal responsibility remain undetermined. The most informative next measurement is a common timeline from cue visibility to physical rest.

## Worked clearance decision

Run `python3 incident_trace.py examples/boundary-case.json` to inspect a synthetic measurement record. At face value the robot travels 198 mm in a 200 mm allowance. With bounded measurement errors of ±6 mm on travel and ±2 mm on clearance, the remaining margin ranges from **−6 to +10 mm**. Either side of the boundary fits the observations. Higher precision at the UART alone would leave this finding unchanged.

For an actual investigation, record all times in milliseconds against a common reference. Include clock alignment error in each stated uncertainty. Use a shared spatial origin, direction and calibrated units for clearance and maximum forward travel during the event, accounting for any excursion before final rest. Enter evidence identifiers for each measurement. The analyser propagates supplied bounds by interval subtraction and reports missing stages. Its output describes one trace. Independent calibration, trace authenticity and the choice of operating clearance remain review tasks.

In the simulated transport campaign, a movement packet can finish after a stop request because transmission is already in progress. A log showing such a packet is therefore compatible with correct FPGA operation. Check whether it was already on the wire at the trigger, whether the next full command sets both wheels to zero, and whether the chassis received it. The independent receiver records completed motion packets in that interval. [Campaign evidence](evidence/campaign.json)
