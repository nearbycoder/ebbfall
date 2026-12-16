#ifndef EBB_FILL_INCLUDED
#define EBB_FILL_INCLUDED
half3 EbbFill(half3 c, half amount) { half l = dot(c, half3(0.2126, 0.7152, 0.0722)); return c * (1 + amount * exp(-l * 9) * half3(1.05, 1.0, 0.92)); }
#endif
