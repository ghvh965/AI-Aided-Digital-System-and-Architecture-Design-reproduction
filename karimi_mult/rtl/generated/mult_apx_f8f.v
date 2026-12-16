// mult_apx_f8f : Fig. 8(f) of Karimi et al. (6 precise components at Stage #1)
module mult_apx_f8f (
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

    wire H3_sum, H3_carry, I54_sum, I54_carry, I54_cout, I76_sum, I76_carry, I76_cout, I4_sum, I4_carry, I4_cout, I23_sum, I23_carry, I23_cout, I2_sum, I2_carry, I87t_sum, I87t_carry, E8_sum, E8_carry, E8_cout, E9_sum, E9_carry, E9_cout, E10_sum, E10_carry, E10_cout, E11_sum, E11_carry, E11_cout, E12_sum, E12_carry, E12_cout, E13_sum, E13_carry, S1_sum, S1_carry, S1_cout, S2_sum, S2_carry, S2_cout, S3_sum, S3_carry, S3_cout, S4_sum, S4_carry, S4_cout, S5_sum, S5_carry, S5_cout, R11_sum, R11_carry, R12_sum, R12_carry, R13_sum, R13_carry, R14_sum, R14_carry;

    ha u_H3 ( .a(pp_c3_2), .b(pp_c3_3), .sum(H3_sum), .carry(H3_carry) );
    comp_3_3_2 u_I54 ( .b1(pp_c5_3), .b2(pp_c5_4), .b3(pp_c5_5), .a1(pp_c4_2), .a2(pp_c4_3), .a3(pp_c4_4), .cin(H3_carry), .sum(I54_sum), .carry(I54_carry), .cout(I54_cout) );
    comp_3_3_2 u_I76 ( .b1(pp_c7_5), .b2(pp_c7_6), .b3(pp_c7_7), .a1(pp_c6_4), .a2(pp_c6_5), .a3(pp_c6_6), .cin(I54_cout), .sum(I76_sum), .carry(I76_carry), .cout(I76_cout) );
    comp_3_2_2_nocin u_I4 ( .b1(pp_c6_1), .b2(pp_c6_2), .b3(pp_c6_3), .a1(pp_c5_1), .a2(pp_c5_2), .sum(I4_sum), .carry(I4_carry), .cout(I4_cout) );
    comp_2_3_2 u_I23 ( .b1(pp_c8_1), .b2(pp_c8_2), .a1(pp_c7_2), .a2(pp_c7_3), .a3(pp_c7_4), .cin(I4_cout), .sum(I23_sum), .carry(I23_carry), .cout(I23_cout) );
    comp_1_2_2 u_I2 ( .b1(pp_c10_0), .a1(pp_c9_0), .a2(pp_c9_1), .cin(I23_cout), .sum(I2_sum), .carry(I2_carry) );
    comp_1_2_2_nocin u_I87t ( .b1(pp_c8_0), .a1(pp_c7_0), .a2(pp_c7_1), .sum(I87t_sum), .carry(I87t_carry) );
    exact_42 u_E8 ( .x1(pp_c8_3), .x2(pp_c8_4), .x3(pp_c8_5), .x4(pp_c8_6), .cin(I76_cout), .sum(E8_sum), .carry(E8_carry), .cout(E8_cout) );
    exact_42 u_E9 ( .x1(pp_c9_2), .x2(pp_c9_3), .x3(pp_c9_4), .x4(pp_c9_5), .cin(E8_cout), .sum(E9_sum), .carry(E9_carry), .cout(E9_cout) );
    exact_42 u_E10 ( .x1(pp_c10_1), .x2(pp_c10_2), .x3(pp_c10_3), .x4(pp_c10_4), .cin(E9_cout), .sum(E10_sum), .carry(E10_carry), .cout(E10_cout) );
    exact_42 u_E11 ( .x1(pp_c11_0), .x2(pp_c11_1), .x3(pp_c11_2), .x4(pp_c11_3), .cin(E10_cout), .sum(E11_sum), .carry(E11_carry), .cout(E11_cout) );
    exact_42 u_E12 ( .x1(pp_c12_0), .x2(pp_c12_1), .x3(pp_c12_2), .x4(1'b0), .cin(E11_cout), .sum(E12_sum), .carry(E12_carry), .cout(E12_cout) );
    fa u_E13 ( .a(pp_c13_0), .b(pp_c13_1), .cin(E12_cout), .sum(E13_sum), .carry(E13_carry) );
    comp_3_2_2_nocin u_S1 ( .b1(pp_c2_0), .b2(pp_c2_1), .b3(pp_c2_2), .a1(pp_c1_0), .a2(pp_c1_1), .sum(S1_sum), .carry(S1_carry), .cout(S1_cout) );
    comp_3_3_2 u_S2 ( .b1(I54_sum), .b2(pp_c4_0), .b3(pp_c4_1), .a1(H3_sum), .a2(pp_c3_0), .a3(pp_c3_1), .cin(S1_cout), .sum(S2_sum), .carry(S2_carry), .cout(S2_cout) );
    comp_3_3_2 u_S3 ( .b1(I76_sum), .b2(I4_carry), .b3(pp_c6_0), .a1(I54_carry), .a2(I4_sum), .a3(pp_c5_0), .cin(S2_cout), .sum(S3_sum), .carry(S3_carry), .cout(S3_cout) );
    comp_3_3_2 u_S4 ( .b1(I23_carry), .b2(I87t_carry), .b3(E8_sum), .a1(I76_carry), .a2(I23_sum), .a3(I87t_sum), .cin(S3_cout), .sum(S4_sum), .carry(S4_carry), .cout(S4_cout) );
    comp_3_3_2 u_S5 ( .b1(I2_carry), .b2(E9_carry), .b3(E10_sum), .a1(I2_sum), .a2(E8_carry), .a3(E9_sum), .cin(S4_cout), .sum(S5_sum), .carry(S5_carry), .cout(S5_cout) );
    fa u_R11 ( .a(E10_carry), .b(E11_sum), .cin(S5_cout), .sum(R11_sum), .carry(R11_carry) );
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
    assign f[9] = S5_sum;
    assign f[10] = S5_carry;
    assign f[11] = R11_sum;
    assign f[12] = R12_sum;
    assign f[13] = R13_sum;
    assign f[14] = R14_sum;
    assign f[15] = R14_carry;
endmodule
