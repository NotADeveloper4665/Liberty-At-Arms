package com.libertyrecomp;
import java.io.StringReader;
public final class OptionTest {
    private static void expect(boolean wanted, String input) throws Exception {
        if (SwappyOption.manualValue(new StringReader(input)) != wanted) throw new AssertionError(input);
    }
    public static void main(String[] args) throws Exception {
        expect(false, "");
        expect(false, "# REX_ANDROID_SWAPPY_30=1\nREX_ANDROID_SWAPPY_300=1\n");
        expect(true, "\uFEFFREX_ANDROID_SWAPPY_30 = 1\r\n");
        expect(false, "REX_ANDROID_SWAPPY_30=1\nREX_ANDROID_SWAPPY_30=0\n");
        expect(true, "REX_ANDROID_SWAPPY_30=0\nREX_ANDROID_SWAPPY_30=1\n");
        System.out.println("Five environment-compatibility cases passed.");
    }
}
