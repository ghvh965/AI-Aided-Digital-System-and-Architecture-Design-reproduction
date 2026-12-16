// mult_apx_d2 : Design #2 = Fig. 10(f) of Karimi et al. (Design #1 with 6 truncated columns)
// Generated structurally from the figure-decoded netlist (model/mult_model.py).
module mult_apx_d2 (
    input  wire [7:0]  a,
    input  wire [7:0]  b,
    output wire [15:0] f
);

    // partial products: pp = a[i] & b[j]
    wire pp_c0_0 = a[0] & b[0];
    wire pp_c1_0 = a[0] & b[1];
    wire pp_c2_0 = a[0] & b[2];
    wire pp_c3_0 = a[0] & b[3];
    wire pp_c4_0 = a[0] & b[4];
    wire pp_c5_0 = a[0] & b[5];
    wire pp_c6_0 = a[0] & b[6];
    wire pp_c7_0 = a[0] & b[7];
    wire pp_c7_1 = a[1] & b[6];
    wire pp_c7_2 = a[2] & b[5];
    wire pp_c7_3 = a[3] & b[4];
    wire pp_c7_4 = a[4] & b[3];
    wire pp_c7_5 = a[5] & b[2];
    wire pp_c7_6 = a[6] & b[1];
    wire pp_c7_7 = a[7] & b[0];
    wire pp_c8_0 = a[1] & b[7];
    wire pp_c8_1 = a[2] & b[6];
    wire pp_c8_2 = a[3] & b[5];
    wire pp_c8_3 = a[4] & b[4];
    wire pp_c8_4 = a[5] & b[3];
    wire pp_c8_5 = a[6] & b[2];
    wire pp_c8_6 = a[7] & b[1];
    wire pp_c9_0 = a[2] & b[7];
    wire pp_c9_1 = a[3] & b[6];
    wire pp_c9_2 = a[4] & b[5];
    wire pp_c9_3 = a[5] & b[4];
    wire pp_c9_4 = a[6] & b[3];
    wire pp_c9_5 = a[7] & b[2];
    wire pp_c10_0 = a[3] & b[7];
    wire pp_c10_1 = a[4] & b[6];
    wire pp_c10_2 = a[5] & b[5];
    wire pp_c10_3 = a[6] & b[4];
    wire pp_c10_4 = a[7] & b[3];
    wire pp_c11_0 = a[4] & b[7];
    wire pp_c11_1 = a[5] & b[6];
    wire pp_c11_2 = a[6] & b[5];
    wire pp_c11_3 = a[7] & b[4];
    wire pp_c12_0 = a[5] & b[7];
    wire pp_c12_1 = a[6] & b[6];
    wire pp_c12_2 = a[7] & b[5];
    wire pp_c13_0 = a[6] & b[7];
    wire pp_c13_1 = a[7] & b[6];
    wire pp_c14_0 = a[7] & b[7];

    wire FA7_sum, FA7_carry, I4p_sum, I4p_carry, I4p_cout, I3p_sum, I3p_carry, I3p_cout, I2p_sum, I2p_carry, I1p_sum, I1p_carry, E10_sum, E10_carry, E10_cout, E11_sum, E11_carry, E11_cout, E12_sum, E12_carry, E12_cout, E13_sum, E13_carry, S4p_sum, S4p_carry, S4p_cout, R9_sum, R9_carry, R10_sum, R10_carry, R11_sum, R11_carry, R12_sum, R12_carry, R13_sum, R13_carry, R14_sum, R14_carry;

    fa u_FA7 ( .a(pp_c7_5), .b(pp_c7_6), .cin(pp_c7_7), .sum(FA7_sum), .carry(FA7_carry) );
    comp_3_3_2 u_I4p ( .b1(pp_c9_3), .b2(pp_c9_4), .b3(pp_c9_5), .a1(pp_c8_4), .a2(pp_c8_5), .a3(pp_c8_6), .cin(FA7_carry), .sum(I4p_sum), .carry(I4p_carry), .cout(I4p_cout) );
    comp_3_3_2_nocin u_I3p ( .b1(pp_c8_1), .b2(pp_c8_2), .b3(pp_c8_3), .a1(pp_c7_2), .a2(pp_c7_3), .a3(pp_c7_4), .sum(I3p_sum), .carry(I3p_carry), .cout(I3p_cout) );
    comp_1_3_2 u_I2p ( .b1(pp_c10_0), .a1(pp_c9_0), .a2(pp_c9_1), .a3(pp_c9_2), .cin(I3p_cout), .sum(I2p_sum), .carry(I2p_carry) );
    comp_1_2_2_nocin u_I1p ( .b1(pp_c8_0), .a1(pp_c7_0), .a2(pp_c7_1), .sum(I1p_sum), .carry(I1p_carry) );
    exact_42 u_E10 ( .x1(pp_c10_1), .x2(pp_c10_2), .x3(pp_c10_3), .x4(pp_c10_4), .cin(I4p_cout), .sum(E10_sum), .carry(E10_carry), .cout(E10_cout) );
    exact_42 u_E11 ( .x1(pp_c11_0), .x2(pp_c11_1), .x3(pp_c11_2), .x4(pp_c11_3), .cin(E10_cout), .sum(E11_sum), .carry(E11_carry), .cout(E11_cout) );
    exact_42 u_E12 ( .x1(pp_c12_0), .x2(pp_c12_1), .x3(pp_c12_2), .x4(1'b0), .cin(E11_cout), .sum(E12_sum), .carry(E12_carry), .cout(E12_cout) );
    fa u_E13 ( .a(pp_c13_0), .b(pp_c13_1), .cin(E12_cout), .sum(E13_sum), .carry(E13_carry) );
    comp_3_3_2_nocin u_S4p ( .b1(I4p_sum), .b2(I3p_carry), .b3(I1p_carry), .a1(FA7_sum), .a2(I3p_sum), .a3(I1p_sum), .sum(S4p_sum), .carry(S4p_carry), .cout(S4p_cout) );
    fa u_R9 ( .a(I4p_carry), .b(I2p_sum), .cin(S4p_cout), .sum(R9_sum), .carry(R9_carry) );
    fa u_R10 ( .a(I2p_carry), .b(E10_sum), .cin(R9_carry), .sum(R10_sum), .carry(R10_carry) );
    fa u_R11 ( .a(E10_carry), .b(E11_sum), .cin(R10_carry), .sum(R11_sum), .carry(R11_carry) );
    fa u_R12 ( .a(E11_carry), .b(E12_sum), .cin(R11_carry), .sum(R12_sum), .carry(R12_carry) );
    fa u_R13 ( .a(E12_carry), .b(E13_sum), .cin(R12_carry), .sum(R13_sum), .carry(R13_carry) );
    fa u_R14 ( .a(E13_carry), .b(pp_c14_0), .cin(R13_carry), .sum(R14_sum), .carry(R14_carry) );

    assign f[0] = pp_c0_0;
    assign f[1] = pp_c1_0;
    assign f[2] = pp_c2_0;
    assign f[3] = pp_c3_0;
    assign f[4] = pp_c4_0;
    assign f[5] = pp_c5_0;
    assign f[6] = pp_c6_0;
    assign f[7] = S4p_sum;
    assign f[8] = S4p_carry;
    assign f[9] = R9_sum;
    assign f[10] = R10_sum;
    assign f[11] = R11_sum;
    assign f[12] = R12_sum;
    assign f[13] = R13_sum;
    assign f[14] = R14_sum;
    assign f[15] = R14_carry;
endmodule
