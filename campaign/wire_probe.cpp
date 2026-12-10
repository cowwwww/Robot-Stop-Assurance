// Independent 8N1 receiver: sample data at bit centres, timestamp the end of
// the final stop bit. No DUT counters, packet flags or internal state are read.
#include "Vstop_path.h"
#include <cstdio>
#include <iostream>
#include <stdexcept>
#include <string>

constexpr int bit_clocks = 434;
constexpr int frame_clocks = 10 * bit_clocks;
constexpr int budget = 250000;  // 5 ms engineering regression threshold

struct Receiver {
    int start = -1;
    unsigned byte = 0;
    std::string line;

    bool sample(int cycle, bool tx, bool &start_of_packet, int &left, int &right) {
        start_of_packet = false;
        if (start < 0) {
            if (!tx) {
                start = cycle;
                byte = 0;
                start_of_packet = line.empty();
            }
            return false;
        }
        int age = cycle - start;
        if (age == bit_clocks / 2 && tx) throw std::runtime_error("invalid start bit");
        for (int bit = 0; bit < 8; ++bit)
            if (age == (bit + 1) * bit_clocks + bit_clocks / 2)
                byte |= unsigned(tx) << bit;
        if (age == 9 * bit_clocks + bit_clocks / 2 && !tx)
            throw std::runtime_error("invalid stop bit");
        if (age != frame_clocks - 1) return false;
        start = -1;
        if (byte != '\n') {
            if (line.size() >= 64) throw std::runtime_error("oversized packet");
            line += char(byte);
            return false;
        }
        if (line.empty()) return false;  // reset synchronisation newline
        int consumed = 0;
        if (std::sscanf(line.c_str(), "{\"T\":11,\"L\":%d,\"R\":%d}%n",
                        &left, &right, &consumed) != 2 || int(line.size()) != consumed)
            throw std::runtime_error("invalid chassis packet");
        line.clear();
        return true;
    }
};

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    int left = std::stoi(argv[1]), right = std::stoi(argv[2]), offset = std::stoi(argv[3]);
    Vstop_path dut;
    Receiver receiver;
    bool moving = false;
    int trigger = -1, first_zero = -1, trailing_motion = 0;
    for (int cycle = 0; cycle < 6000000; ++cycle) {
        dut.reset = cycle < 8;
        dut.release_event = cycle == 200000;
        dut.stop_event = cycle == trigger;  // exactly one sampled edge
        dut.left = left;
        dut.right = right;
        dut.clk = 0; dut.eval();
        dut.clk = 1; dut.eval();
        bool packet_start;
        int l = 0, r = 0;
        bool complete = receiver.sample(cycle, dut.tx, packet_start, l, r);
        if (trigger < 0 && moving && packet_start && offset >= 0)
            trigger = cycle + offset + 1;
        if (complete) {
            if (cycle < 200000 && (l || r)) {
                std::cerr << "MOTION_BEFORE_RELEASE\n"; return 1;
            }
            if (first_zero >= 0) {
                if (l || r) { std::cerr << "UNCOMMANDED_RESTART\n"; return 1; }
                std::cout << first_zero - trigger << " " << trailing_motion << "\n";
                return 0;
            }
            if (trigger >= 0 && cycle >= trigger) {
                if (l == 0 && r == 0) first_zero = cycle;
                else ++trailing_motion;
            } else if (l || r) {
                if ((l > 0) - (l < 0) != (left > 0) - (left < 0) ||
                    (r > 0) - (r < 0) != (right > 0) - (right < 0))
                    throw std::runtime_error("drive precondition failed");
                moving = true;
                if (offset < 0 && trigger < 0) trigger = cycle + 16;
            }
        }
        if (trigger >= 0 && first_zero < 0 && cycle - trigger > budget) {
            std::cerr << "ZERO_COMMAND_DEADLINE\n"; return 1;
        }
    }
    std::cerr << "MISSING_SCENARIO_COMPLETION\n";
    return 1;
}
