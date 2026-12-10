// The harness exposes only external stimulus and the serial wire to the driver.
module stop_path(input logic clk, reset, stop_event, release_event,
                 input logic signed [15:0] left, right, output logic tx);
  logic stopped;
  safety_stop latch(.clk, .reset, .stop_event, .release_event, .stopped);
  chassis_json_tx #(.MAX_MMPS(200), .MIN_RUN_PWM(56), .LINEAR_FROM_MIN(1),
    .START_PWM(75), .START_PACKETS(6), .REARM_PACKETS(5), .MAX_PWM(90),
    .MIN_TURN_PWM(85), .PERIOD_CLKS(1000000)) transport(
    .clk, .reset, .inhibit(stopped), .left, .right, .tx, .busy(),
    .packet_done(), .packet_zero(), .sent_left_mmps(), .sent_right_mmps());
endmodule
