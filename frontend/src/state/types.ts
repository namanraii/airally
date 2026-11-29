export type Group = "infant" | "child" | "adult" | "older_adult";

export interface Member {
  group: Group;
  respiratory: boolean;
  heart: boolean;
  pregnant: boolean;
}

export interface Profile {
  household: Member[];
  home_type: "apartment" | "house";
  leakiness: "tight" | "average" | "leaky";
  main_room_area_m2: number;
  has_purifier: boolean;
  purifier_cadr_m3h: number | null;
  cooking_fuel: "lpg_png" | "induction" | "biomass" | "other";
  heating: "none" | "electric" | "biomass_coal" | "other";
  commute_mode: "walk" | "cycle" | "two_wheeler" | "car" | "bus_metro" | "wfh";
  commute_km_one_way: number;
  commute_days_per_week: number;
  usual_exercise_hour: number | null;
  budget_band: "free" | "low" | "medium" | "high";
  goals: Array<"exposure" | "emissions">;
}

export interface Place {
  label: string;
  lat: number;
  lon: number;
  country: string;
}

export const quickProfile = (): Profile => ({
  household: [
    { group: "adult", respiratory: false, heart: false, pregnant: false },
    { group: "infant", respiratory: false, heart: false, pregnant: false },
    { group: "older_adult", respiratory: true, heart: false, pregnant: false },
  ],
  home_type: "apartment",
  leakiness: "average",
  main_room_area_m2: 14,
  has_purifier: false,
  purifier_cadr_m3h: null,
  cooking_fuel: "lpg_png",
  heating: "none",
  commute_mode: "two_wheeler",
  commute_km_one_way: 8,
  commute_days_per_week: 5,
  usual_exercise_hour: 7,
  budget_band: "low",
  goals: ["exposure", "emissions"],
});

export const delhi: Place = { label: "Delhi, Delhi", lat: 28.61, lon: 77.21, country: "IN" };
