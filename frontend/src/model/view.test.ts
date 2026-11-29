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
    aqi: { value: 1, valid: true, category: null, dominant_pollutant: null },
    smog: { level: "low", index: 1 },
    series_pm25: [],
    series_time: [],
    windows: { exercise: { start: "14:00", end: "16:00", mean_pm25: 40 } },
    confidence_label: "Model estimate",
  });
  expect(items.map((item) => item.key)).toEqual(["exercise"]);
});
