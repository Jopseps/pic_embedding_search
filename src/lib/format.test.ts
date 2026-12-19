import { describe, expect, it } from "vitest";
import { fmtEta } from "./format";

describe("fmtEta", () => {
    it("shows seconds, minutes and hours", () => {
        expect(fmtEta(42)).toBe("42s");
        expect(fmtEta(125)).toBe("2m 5s");
        expect(fmtEta(7200)).toBe("2h 0m");
        expect(fmtEta(5400 + 59)).toBe("1h 30m");
    });

    it("never prints 60 seconds", () => {
        expect(fmtEta(119.6)).toBe("2m 0s");
    });

    it("shows a dash for nonsense", () => {
        expect(fmtEta(-1)).toBe("—");
        expect(fmtEta(Number.NaN)).toBe("—");
    });
});
