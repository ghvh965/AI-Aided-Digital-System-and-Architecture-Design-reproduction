// -----------------------------------------------------------------------------
// Exhaustive testbench for a 8x8 unsigned multiplier DUT (a,b -> f).
// Applies all 65536 input pairs, dumps "a b f" hex lines to rtl_dump.txt
// (compared bit-exactly against the Python golden model by compare_golden.py)
// and, for the exact Dadda baseline, checks f === a*b on every vector.
//
// Compile-time macros:
//   DUT_MOD : name of the multiplier module (default mult_apx_d1)
// -----------------------------------------------------------------------------
`ifndef DUT_MOD
`define DUT_MOD mult_apx_d1
`endif

module tb_mult;
    reg  [7:0]  a;
    reg  [7:0]  b;
    wire [15:0] f;
    integer i, j, fd, errs;
    reg [15:0] expected;

    `DUT_MOD u_dut (.a(a), .b(b), .f(f));

    initial begin
        errs = 0;
        fd = $fopen("rtl_dump.txt", "w");
        if (fd == 0) begin
            $display("ERROR: cannot open rtl_dump.txt");
            $finish;
        end
        for (i = 0; i < 256; i = i + 1) begin
            for (j = 0; j < 256; j = j + 1) begin
                a = i[7:0];
                b = j[7:0];
                #1;
                $fdisplay(fd, "%02x %02x %04x", a, b, f);
                expected = i[15:0] * j[15:0];
                if (f !== expected)
                    errs = errs + 1;
            end
        end
        $fclose(fd);
        $display("SIM_DONE VECTORS=65536 EXACT_MISMATCHES=%0d EXACT_PASS=%0d", errs, (errs == 0));
        if (errs == 0)
            $display("EXACT_CHECK PASS");
        else
            $display("EXACT_CHECK FAIL");
        $finish;
    end
endmodule
