// -----------------------------------------------------------------------------
// Derived multicolumn compressors of the 3,3:2 compressor (Appendix I, Table 6)
//
// Naming: "n_b,n_a:2" = n_b inputs from the HIGHER column (weight 2^(k+1)),
//                       n_a inputs from the LOWER column (weight 2^k).
// Generic logic (comp_gen) follows Fig. 2(b) with n_b/n_a sized FA/HA/wire:
//   s_a,c_a = (XOR, carry) of the a-inputs (3: FA, 2: HA, 1: wire c_a=0)
//   s_b,cout= (XOR, carry) of the b-inputs (3: FA, 2: HA, 1: wire cout=0)
//   with Cin   : sum = s_a ^ cin ; carry = s_b | c_a | (s_a & cin)
//   without Cin: sum = s_a       ; carry = s_b | c_a
// -----------------------------------------------------------------------------
module comp_gen #(
    parameter NB = 3,
    parameter NA = 3,
    parameter HAS_CIN = 1
) (
    input  wire b1, b2, b3,
    input  wire a1, a2, a3,
    input  wire cin,
    output wire sum,
    output wire carry,
    output wire cout
);
    wire s_a, c_a, s_b, c_b;

    generate
        if (NA == 3) begin : g_na3
            assign s_a = a1 ^ a2 ^ a3;
            assign c_a = (a1 & a2) | (a1 & a3) | (a2 & a3);
        end else if (NA == 2) begin : g_na2
            assign s_a = a1 ^ a2;
            assign c_a = a1 & a2;
        end else begin : g_na1
            assign s_a = a1;
            assign c_a = 1'b0;
        end

        if (NB == 3) begin : g_nb3
            assign s_b = b1 ^ b2 ^ b3;
            assign c_b = (b1 & b2) | (b1 & b3) | (b2 & b3);
        end else if (NB == 2) begin : g_nb2
            assign s_b = b1 ^ b2;
            assign c_b = b1 & b2;
        end else begin : g_nb1
            assign s_b = b1;
            assign c_b = 1'b0;
        end

        if (HAS_CIN != 0) begin : g_cin
            assign sum   = s_a ^ cin;
            assign carry = s_b | c_a | (s_a & cin);
        end else begin : g_nocin
            assign sum   = s_a;
            assign carry = s_b | c_a;
        end
    endgenerate

    assign cout = c_b;
endmodule

// ---------------- Table 6 wrappers -------------------------------------------
module comp_3_3_2_nocin (
    input wire b1, b2, b3, input wire a1, a2, a3,
    output wire sum, carry, cout);
    comp_gen #(.NB(3), .NA(3), .HAS_CIN(0)) u (
        .b1(b1), .b2(b2), .b3(b3), .a1(a1), .a2(a2), .a3(a3), .cin(1'b0),
        .sum(sum), .carry(carry), .cout(cout));
endmodule

module comp_3_2_2_nocin (
    input wire b1, b2, b3, input wire a1, a2,
    output wire sum, carry, cout);
    comp_gen #(.NB(3), .NA(2), .HAS_CIN(0)) u (
        .b1(b1), .b2(b2), .b3(b3), .a1(a1), .a2(a2), .a3(1'b0), .cin(1'b0),
        .sum(sum), .carry(carry), .cout(cout));
endmodule

module comp_2_3_2 (
    input wire b1, b2, input wire a1, a2, a3, input wire cin,
    output wire sum, carry, cout);
    comp_gen #(.NB(2), .NA(3), .HAS_CIN(1)) u (
        .b1(b1), .b2(b2), .b3(1'b0), .a1(a1), .a2(a2), .a3(a3), .cin(cin),
        .sum(sum), .carry(carry), .cout(cout));
endmodule

module comp_2_2_2 (
    input wire b1, b2, input wire a1, a2, input wire cin,
    output wire sum, carry, cout);
    comp_gen #(.NB(2), .NA(2), .HAS_CIN(1)) u (
        .b1(b1), .b2(b2), .b3(1'b0), .a1(a1), .a2(a2), .a3(1'b0), .cin(cin),
        .sum(sum), .carry(carry), .cout(cout));
endmodule

module comp_1_3_2 (
    input wire b1, input wire a1, a2, a3, input wire cin,
    output wire sum, carry);
    comp_gen #(.NB(1), .NA(3), .HAS_CIN(1)) u (
        .b1(b1), .b2(1'b0), .b3(1'b0), .a1(a1), .a2(a2), .a3(a3), .cin(cin),
        .sum(sum), .carry(carry), .cout());
endmodule

module comp_1_2_2 (
    input wire b1, input wire a1, a2, input wire cin,
    output wire sum, carry);
    comp_gen #(.NB(1), .NA(2), .HAS_CIN(1)) u (
        .b1(b1), .b2(1'b0), .b3(1'b0), .a1(a1), .a2(a2), .a3(1'b0), .cin(cin),
        .sum(sum), .carry(carry), .cout());
endmodule

module comp_1_2_2_nocin (
    input wire b1, input wire a1, a2,
    output wire sum, carry);
    comp_gen #(.NB(1), .NA(2), .HAS_CIN(0)) u (
        .b1(b1), .b2(1'b0), .b3(1'b0), .a1(a1), .a2(a2), .a3(1'b0), .cin(1'b0),
        .sum(sum), .carry(carry), .cout());
endmodule
