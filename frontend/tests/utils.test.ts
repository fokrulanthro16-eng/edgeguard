import { describe, expect, it } from "vitest";

import { capitalize, cn, formatBytes, formatDuration, formatPercent } from "@/lib/utils";

describe("cn", () => {
  it("merges class names and dedupes conflicting tailwind classes", () => {
    expect(cn("px-2", "px-4")).toBe("px-4");
    expect(cn("text-sm", undefined, false, "font-bold")).toBe("text-sm font-bold");
  });
});

describe("capitalize", () => {
  it("uppercases the first letter only", () => {
    expect(capitalize("critical")).toBe("Critical");
  });

  it("handles empty strings safely", () => {
    expect(capitalize("")).toBe("");
  });
});

describe("formatBytes", () => {
  it("renders sub-1GB values in MB", () => {
    expect(formatBytes(512)).toBe("512 MB");
  });

  it("renders 1024MB and above in GB", () => {
    expect(formatBytes(2048)).toBe("2.0 GB");
  });
});

describe("formatPercent", () => {
  it("rounds to the nearest whole percent", () => {
    expect(formatPercent(42.6)).toBe("43%");
  });
});

describe("formatDuration", () => {
  it("formats seconds only", () => {
    expect(formatDuration(45)).toBe("45s");
  });

  it("formats minutes and seconds", () => {
    expect(formatDuration(125)).toBe("2m 5s");
  });

  it("formats hours and minutes", () => {
    expect(formatDuration(3725)).toBe("1h 2m");
  });
});
