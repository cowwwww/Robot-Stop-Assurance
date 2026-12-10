# Robot Stop Assurance

How much can a passing FPGA stop test tell an investigator about a robot that crossed a stopping boundary? This project replays the stop-command path of a camera-guided robot, tests a competing stop and release request, and uses the evidence in a [worked incident responsibility review](INCIDENT-REVIEW.md).

**Finding.** The original forward-drive replay peaked at 3.734 ms. A second bench that observes only the serial wire found a slower case: **3.994 ms while reversing**. Signed wheel commands take more bytes to transmit. A command already on the wire can finish after the request and delay the first complete dual-zero packet. Neither measurement includes camera recognition or physical braking.

## Wire-level campaign

| Drive command | Timing cases | Fastest zero packet | Slowest zero packet |
| --- | ---: | ---: | ---: |
| Forward | 10 | 1.823 ms | 3.820 ms |
| Reverse | 10 | 1.823 ms | 3.994 ms |
| Pivot | 10 | 1.823 ms | 3.907 ms |
| One wheel stationary | 10 | 1.823 ms | 3.734 ms |

Every run starts from reset, establishes motion, applies a one-clock stop pulse and observes two successive zero packets. All 40 cases satisfied the 5 ms regression target. Three independently injected RTL defects produced three distinct counterexamples: motion before release, a missed zero-command deadline and an uncommanded restart. The original latch-priority check exercises a fourth defect. [Verification argument](VERIFICATION.md) · [Trial data and fault outcomes](evidence/campaign.json)

## From a wire trace to an incident decision

A synthetic field record gives a nominal **2 mm** stopping margin. Propagating its measurement uncertainty leaves **−6 to +10 mm**: the observations cannot settle whether the robot crossed the boundary. The investigation tool separates five event timestamps, identifies missing evidence and evaluates the distance margin. The [worked review](INCIDENT-REVIEW.md) connects those findings to competing causal explanations and the decisions under each party’s control.

## Reference replay


| Question | Method | Result |
| --- | --- | --- |
| Does stop win if release is asserted on the same clock? | An independent SystemVerilog bench sets each prior latch state, then exercises all eight combinations of reset, stop and release. | All 16 binary transitions met the expected next-state rule. |
| Can the bench detect a real change in behaviour? | A temporary copy of the source gives release priority over stop when reset is low. | The simultaneous-request assertion flags the wrong output. |
| How long until both zero-speed commands have left the FPGA? | The original robot project's transport bench decodes the simulated UART waveform through the final stop bit. It exercises two request-source labels and three packet phases over twelve trials. | Observed intervals of 1.82346, 2.43168 and 3.73368 ms at 50 MHz. |

The trials are deterministic. The maximum describes the sampled phases. The bench supplies an already-decoded stop event and ends at the transmitter. Camera recognition, receiver acceptance, wheel slip and braking require separate evidence. [Machine-readable results and source hashes](evidence/replay.json)

## Reproduce

Use Python 3.9+, Git, Verilator 5 with timing support, Make and a C++ compiler supported by Verilator. The recorded run used Verilator 5.052. From this repository:

```sh
git clone https://github.com/cowwwww/FPGA-vision-robot.git ../fpga-stop-source
python3 review.py ../fpga-stop-source --output my-replay.json
python3 check_sensitivity.py ../fpga-stop-source
python3 campaign.py ../fpga-stop-source --output campaign-results.json
python3 incident_trace.py examples/boundary-case.json
python3 -m unittest -v
```

A successful replay exits with status zero and writes the trial counts, latencies, simulator version and input hashes to the requested file. The sensitivity check succeeds only when the injected change triggers the expected assertion. All HDL builds use temporary directories. The tools run offline after cloning. The GitHub Actions workflow repeats the checks and archives its JSON evidence.

## Provenance

This repository contributes the latch test, mutation check, evidence runner and hypothetical incident analysis. The transport bench, FPGA modules and timing configuration come from the [pinned robot revision](https://github.com/cowwwww/FPGA-vision-robot/tree/6aa44da5ef5c6d8a310ceed2cb588b7dcf500601). The runner reads those Git objects directly so local edits to the checkout cannot change the inputs.

The [incident review](INCIDENT-REVIEW.md) traces the evidence from cue visibility to physical rest, identifies competing causes and assigns follow-up measurements. Its NSW workplace discussion uses regulator guidance. Certification, legal findings and permission for public operation require evidence beyond this simulation.
