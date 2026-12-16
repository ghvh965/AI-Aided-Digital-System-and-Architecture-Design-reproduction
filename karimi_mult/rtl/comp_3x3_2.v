// -----------------------------------------------------------------------------
// comp_3_3_2 : multicolumn 3,3:2 inexact compressor (Karimi et al., Fig. 2(b))
//
// Inputs : a1,a2,a3  partial products of column 2^k        (weight 2^k)
//          b1,b2,b3  partial products of column 2^(k+1)    (weight 2^(k+1))
//          cin       carry-in from previous compressor     (weight 2^k)
// Outputs: sum       (weight 2^k)
//          carry     (weight 2^(k+1))
//          cout      (weight 2^(k+2))
//
// Fig. 2(b) inner structure: FA(b1,b2,b3) -> s_b, c_b(=cout)
//                            FA(a1,a2,a3) -> s_a, c_a
//                            HA(s_a, cin) -> sum, h
//                            OR3(s_b, c_a, h) -> carry
// -----------------------------------------------------------------------------
module comp_3_3_2 (
    input  wire b1, b2, b3,
    input  wire a1, a2, a3,
    input  wire cin,
    output wire sum,
    output wire carry,
    output wire cout
);
    wire s_a, c_a, s_b, c_b, h;
    // FA on the a-side (column 2^k)
    assign s_a = a1 ^ a2 ^ a3;
    assign c_a = (a1 & a2) | (a1 & a3) | (a2 & a3);
    // FA on the b-side (column 2^(k+1)); its carry-out is Cout
    assign s_b = b1 ^ b2 ^ b3;
    assign c_b = (b1 & b2) | (b1 & b3) | (b2 & b3);
    // HA on (s_a, cin)
    assign sum = s_a ^ cin;
    assign h   = s_a & cin;
    // 3-input OR
    assign carry = s_b | c_a | h;
    assign cout  = c_b;
endmodule
