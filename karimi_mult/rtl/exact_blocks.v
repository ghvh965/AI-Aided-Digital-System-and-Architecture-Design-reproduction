// -----------------------------------------------------------------------------
// Exact building blocks: half adder, full adder, exact 4:2 compressor.
// -----------------------------------------------------------------------------
module ha (
    input  wire a, b,
    output wire sum, carry
);
    assign sum   = a ^ b;
    assign carry = a & b;
endmodule

module fa (
    input  wire a, b, cin,
    output wire sum, carry
);
    assign sum   = a ^ b ^ cin;
    assign carry = (a & b) | (a & cin) | (b & cin);
endmodule

// Exact 4:2 compressor (standard convention):
//   x1 + x2 + x3 + x4 + cin = sum + 2*carry + 2*cout   (all inputs weight 2^k)
//   cout = maj(x1,x2,x3) is independent of cin and has weight 2^(k+1), the same
//   as carry; in the MSB exact chain cout feeds the cin of the 4:2 at column
//   k+1 (weight 2^(k+1)), which is exactly one column up.
module exact_42 (
    input  wire x1, x2, x3, x4, cin,
    output wire sum, carry, cout
);
    wire s3;
    assign s3    = x1 ^ x2 ^ x3;
    assign cout  = (x1 & x2) | (x1 & x3) | (x2 & x3);
    assign sum   = s3 ^ x4 ^ cin;
    assign carry = (s3 & x4) | (s3 & cin) | (x4 & cin);
endmodule
