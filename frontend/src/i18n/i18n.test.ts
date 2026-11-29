import { dictionaryKeys, translate } from "./index";
import { en } from "./en";
import { hi } from "./hi";

test("hindi has every english key", () => {
  for (const key of dictionaryKeys()) {
    expect(hi[key].length).toBeGreaterThan(0);
    expect(translate("en", key)).toBe(en[key]);
  }
});
