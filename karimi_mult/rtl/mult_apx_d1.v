// mult_apx_d1 : Design #1 = Fig. 8(d) of Karimi et al.
// Generated structurally from the figure-decoded netlist (model/mult_model.py).
// PP assignment: triangle row r -> canonical column PP k = r - |c-7| (A index ascending).
module mult_apx_d1 (
    input  wire [7:0]  a,
    input  wire [7:0]  b,
    output wire [15:0] f
);

    // partial products: pp = a[i] & b[j]
    wire pp_c0_0 = a[0] & b[0];
    wire pp_c1_0 = a[0] & b[1];
    wire pp_c1_1 = a[1] & b[0];
    wire pp_c2_0 = a[0] & b[2];
    wire pp_c2_1 = a[1] & b[1];
    wire pp_c2_2 = a[2] & b[0];
    wire pp_c3_0 = a[0] & b[3];
    wire pp_c3_1 = a[1] & b[2];
    wire pp_c3_2 = a[2] & b[1];
    wire pp_c3_3 = a[3] & b[0];
    wire pp_c4_0 = a[0] & b[4];
    wire pp_c4_1 = a[1] & b[3];
    wire pp_c4_2 = a[2] & b[2];
    wire pp_c4_3 = a[3] & b[1];
    wire pp_c4_4 = a[4] & b[0];
    wire pp_c5_0 = a[0] & b[5];
    wire pp_c5_1 = a[1] & b[4];
    wire pp_c5_2 = a[2] & b[3];
    wire pp_c5_3 = a[3] & b[2];
    wire pp_c5_4 = a[4] & b[1];
    wire pp_c5_5 = a[5] & b[0];
    wire pp_c6_0 = a[0] & b[6];
    wire pp_c6_1 = a[1] & b[5];
    wire pp_c6_2 = a[2] & b[4];
    wire pp_c6_3 = a[3] & b[3];
    wire pp_c6_4 = a[4] & b[2];
    wire pp_c6_5 = a[5] & b[1];
    wire pp_c6_6 = a[6] & b[0];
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

    wire E5_sum, E5_carry, I7_sum, I7_carry, I7_cout, I6_sum, I6_carry, I6_cout, I5_sum, I5_carry, I5_cout, I4_sum, I4_carry, I4_cout, I3_sum, I3_carry, I3_cout, I2_sum, I2_carry, I1_sum, I1_carry, E10_sum, E10_carry, E10_cout, E11_sum, E11_carry, E11_cout, E12_sum, E12_carry, E12_cout, E13_sum, E13_carry, S1_sum, S1_carry, S1_cout, S2_sum, S2_carry, S2_cout, S3_sum, S3_carry, S3_cout, S4_sum, S4_carry, S4_cout, R9_sum, R9_carry, R10_sum, R10_carry, R11_sum, R11_carry, R12_sum, R12_carry, R13_sum, R13_carry, R14_sum, R14_carry;

    ha u_E5 ( .a(pp_c3_2), .b(pp_c3_3), .sum(E5_sum), .carry(E5_carry) );
    comp_3_3_2 u_I7 ( .b1(pp_c5_3), .b2(pp_c5_4), .b3(pp_c5_5), .a1(pp_c4_2), .a2(pp_c4_3), .a3(pp_c4_4), .cin(E5_carry), .sum(I7_sum), .carry(I7_carry), .cout(I7_cout) );
    comp_3_3_2 u_I6 ( .b1(pp_c7_5), .b2(pp_c7_6), .b3(pp_c7_7), .a1(pp_c6_4), .a2(pp_c6_5), .a3(pp_c6_6), .cin(I7_cout), .sum(I6_sum), .carry(I6_carry), .cout(I6_cout) );
    comp_3_3_2 u_I5 ( .b1(pp_c9_3), .b2(pp_c9_4), .b3(pp_c9_5), .a1(pp_c8_4), .a2(pp_c8_5), .a3(pp_c8_6), .cin(I6_cout), .sum(I5_sum), .carry(I5_carry), .cout(I5_cout) );
    comp_3_2_2_nocin u_I4 ( .b1(pp_c6_1), .b2(pp_c6_2), .b3(pp_c6_3), .a1(pp_c5_1), .a2(pp_c5_2), .sum(I4_sum), .carry(I4_carry), .cout(I4_cout) );
    comp_3_3_2 u_I3 ( .b1(pp_c8_1), .b2(pp_c8_2), .b3(pp_c8_3), .a1(pp_c7_2), .a2(pp_c7_3), .a3(pp_c7_4), .cin(I4_cout), .sum(I3_sum), .carry(I3_carry), .cout(I3_cout) );
    comp_1_3_2 u_I2 ( .b1(pp_c10_0), .a1(pp_c9_0), .a2(pp_c9_1), .a3(pp_c9_2), .cin(I3_cout), .sum(I2_sum), .carry(I2_carry) );
    comp_1_2_2_nocin u_I1 ( .b1(pp_c8_0), .a1(pp_c7_0), .a2(pp_c7_1), .sum(I1_sum), .carry(I1_carry) );
    exact_42 u_E10 ( .x1(pp_c10_1), .x2(pp_c10_2), .x3(pp_c10_3), .x4(pp_c10_4), .cin(I5_cout), .sum(E10_sum), .carry(E10_carry), .cout(E10_cout) );
    exact_42 u_E11 ( .x1(pp_c11_0), .x2(pp_c11_1), .x3(pp_c11_2), .x4(pp_c11_3), .cin(E10_cout), .sum(E11_sum), .carry(E11_carry), .cout(E11_cout) );
    exact_42 u_E12 ( .x1(pp_c12_0), .x2(pp_c12_1), .x3(pp_c12_2), .x4(1'b0), .cin(E11_cout), .sum(E12_sum), .carry(E12_carry), .cout(E12_cout) );
    fa u_E13 ( .a(pp_c13_0), .b(pp_c13_1), .cin(E12_cout), .sum(E13_sum), .carry(E13_carry) );
    comp_3_2_2_nocin u_S1 ( .b1(pp_c2_0), .b2(pp_c2_1), .b3(pp_c2_2), .a1(pp_c1_0), .a2(pp_c1_1), .sum(S1_sum), .carry(S1_carry), .cout(S1_cout) );
    comp_3_3_2 u_S2 ( .b1(I7_sum), .b2(pp_c4_0), .b3(pp_c4_1), .a1(E5_sum), .a2(pp_c3_0), .a3(pp_c3_1), .cin(S1_cout), .sum(S2_sum), .carry(S2_carry), .cout(S2_cout) );
    comp_3_3_2 u_S3 ( .b1(I6_sum), .b2(I4_carry), .b3(pp_c6_0), .a1(I7_carry), .a2(I4_sum), .a3(pp_c5_0), .cin(S2_cout), .sum(S3_sum), .carry(S3_carry), .cout(S3_cout) );
    comp_3_3_2 u_S4 ( .b1(I5_sum), .b2(I3_carry), .b3(I1_carry), .a1(I6_carry), .a2(I3_sum), .a3(I1_sum), .cin(S3_cout), .sum(S4_sum), .carry(S4_carry), .cout(S4_cout) );
    fa u_R9 ( .a(I5_carry), .b(I2_sum), .cin(S4_cout), .sum(R9_sum), .carry(R9_carry) );
    fa u_R10 ( .a(I2_carry), .b(E10_sum), .cin(R9_carry), .sum(R10_sum), .carry(R10_carry) );
    fa u_R11 ( .a(E10_carry), .b(E11_sum), .cin(R10_carry), .sum(R11_sum), .carry(R11_carry) );
    fa u_R12 ( .a(E11_carry), .b(E12_sum), .cin(R11_carry), .sum(R12_sum), .carry(R12_carry) );
    fa u_R13 ( .a(E12_carry), .b(E13_sum), .cin(R12_carry), .sum(R13_sum), .carry(R13_carry) );
    fa u_R14 ( .a(E13_carry), .b(pp_c14_0), .cin(R13_carry), .sum(R14_sum), .carry(R14_carry) );

    assign f[0] = pp_c0_0;
    assign f[1] = S1_sum;
    assign f[2] = S1_carry;
    assign f[3] = S2_sum;
    assign f[4] = S2_carry;
    assign f[5] = S3_sum;
    assign f[6] = S3_carry;
    assign f[7] = S4_sum;
    assign f[8] = S4_carry;
    assign f[9] = R9_sum;
    assign f[10] = R10_sum;
    assign f[11] = R11_sum;
    assign f[12] = R12_sum;
    assign f[13] = R13_sum;
    assign f[14] = R14_sum;
    assign f[15] = R14_carry;
endmodule
