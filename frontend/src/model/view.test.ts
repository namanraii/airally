import { listedWindows, memberKey, pollutantName, roundish } from "./view";

test("roundish hides a missing number", () => {
  expect(roundish(15.6)).toBe("16");
  expect(roundish(null)).toBe("—");
});

test("pollutant names stay readable", () => {
  expect(pollutantName("pm2_5")).toBe("PM2.5");
  expect(pollutantName("o3")).toBe("O₃");
  expect(pollutantName(null)).toBe("—");
});

test("member and window lists stay stable", () => {
  expect(memberKey("older_adult")).toBe("older");
  expect(memberKey("other")).toBe("adult");
  const items = listedWindows({
    windows: { exercise: { start: "14:00", end: "16:00", mean_pm25: 40 } },
  });
  expect(items.map((item) => item.key)).toEqual(["exercise"]);
});
