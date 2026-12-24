// A host diagnostic. These checks are independent of the proof checker.
#include <fenv.h>
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <xmmintrin.h>

_Static_assert(FLT_RADIX == 2 && DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 &&
               DBL_MIN_EXP == -1021 && sizeof(double) == 8, "binary64 required");

#define CHECK(test) do { if (!(test)) { \
    fprintf(stderr, "FP check failed at line %d: %s\n", __LINE__, #test); return 1; \
} } while (0)

int main(void) {
    unsigned csr = _mm_getcsr();
    CHECK(fegetround() == FE_TONEAREST);
    // MXCSR rounding bits, flush-to-zero and denormals-are-zero must all be clear.
    CHECK((csr & (0x6000u | 0x8000u | 0x40u)) == 0);
    CHECK((csr & 0x1f80u) == 0x1f80u); // exceptions masked
    volatile double tiny = DBL_TRUE_MIN, half = 0.5;
    CHECK(tiny + tiny == 0x1p-1073);
    CHECK(tiny * half == 0.0);
    CHECK(3.0 * tiny * half == 0x1p-1073);
    CHECK(signbit(-tiny * half));
    volatile double huge = 0x1p1023;
    CHECK(isinf(huge + huge));
    volatile double infinity = INFINITY;
    CHECK(isnan(infinity - infinity));
    volatile double x = 1.0 + 0x1p-27, y = 1.0 - 0x1p-27;
    CHECK(x * y - 1.0 == 0.0);
    CHECK(fma(x, y, -1.0) == -0x1p-54);
    volatile double a = 0x1p53, b = 1.0, c = -0x1p53;
    double left = (a + b) + c, right = a + (b + c);
    CHECK(left == 0.0 && !signbit(left) && right == 1.0);
    printf("binary64, nearest-even, gradual underflow, MXCSR=%#x, left=%g, right=%g\n",
           csr, left, right);
    return 0;
}
