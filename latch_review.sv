`timescale 1ns/1ps
module latch_review;
  logic clk = 0;
  logic reset, stop_event, release_event, stopped;
  always #5 clk = ~clk;
  safety_stop dut(.*);

  task automatic sample(input bit r, s, u, expected);
    @(negedge clk);
    {reset, stop_event, release_event} = {r, s, u};
    @(posedge clk);
    #1;
    if (stopped !== expected)
      $fatal(1, "reset=%b stop=%b release=%b expected=%b observed=%b",
             r, s, u, expected, stopped);
  endtask

  initial begin
    for (int prior = 0; prior < 2; prior++) begin
      for (int inputs = 0; inputs < 8; inputs++) begin
        sample(1, 0, 0, 1);
        if (prior == 0) sample(0, 0, 1, 0);
        sample(inputs[2], inputs[1], inputs[0],
               inputs[2] || inputs[1] || (prior[0] && !inputs[0]));
      end
    end
    $display("PASS all 16 latch transitions");
    $finish;
  end
endmodule
