import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { AqiBadge } from "./AqiBadge";
import { Chart } from "./Chart";
import { loadProfile, saveProfile } from "../state/storage";
import { quickProfile } from "../state/types";

test("badge shows text and a shape, not colour alone", () => {
  render(<AqiBadge value={180} label="Poor" severity={3} icon="diamond" />);
  expect(screen.getByText("Poor")).toBeInTheDocument();
  expect(screen.getByText("180")).toBeInTheDocument();
  expect(screen.getByText("◆")).toBeInTheDocument();
});

test("chart table alternative toggles", async () => {
  const user = userEvent.setup();
  render(<Chart times={["08:00", "09:00"]} values={[120, 40]} label="PM trend" tableLabel="View as table" hideLabel="Hide table" />);
  expect(screen.getByRole("img", { name: "PM trend" })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "View as table" }));
  expect(screen.getByRole("table")).toBeInTheDocument();
  expect(screen.getByText("120")).toBeInTheDocument();
});

test("badge has no axe violations", async () => {
  const { container } = render(<AqiBadge value={40} label="Good" severity={0} icon="circle" />);
  expect((await axe(container)).violations).toEqual([]);
});

test("profile storage is versioned", () => {
  localStorage.clear();
  expect(loadProfile()).toBeNull();
  saveProfile(quickProfile());
  expect(loadProfile()?.household.length).toBe(3);
  localStorage.setItem("airally.profile.v1", "{");
  expect(loadProfile()).toBeNull();
});
