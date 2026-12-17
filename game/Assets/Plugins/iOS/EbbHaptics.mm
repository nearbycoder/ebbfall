// The buzzer of an iPhone, through the system's own taps: they follow the phone's settings and do nothing on an iPad, which has no buzzer.
#import <UIKit/UIKit.h>

extern "C" void EbbTap(float low, float high)
{
    static UIImpactFeedbackGenerator *taps[3]; static const UIImpactFeedbackStyle styles[3] = { UIImpactFeedbackStyleLight, UIImpactFeedbackStyleMedium, UIImpactFeedbackStyleHeavy };
    float all = low + high;
    int i = all < 0.6f ? 0 : all < 1.1f ? 1 : 2; if (taps[i] == nil) taps[i] = [[UIImpactFeedbackGenerator alloc] initWithStyle: styles[i]];
    [taps[i] impactOccurredWithIntensity: fminf(1.0f, 0.35f + all * 0.45f)]; [taps[i] prepare];      // awake for the next one, or it comes late
}
