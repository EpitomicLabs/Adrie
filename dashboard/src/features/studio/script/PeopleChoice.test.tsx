/// <reference types="bun-types" />

import { afterEach, expect, test } from "bun:test";
import { cleanup, fireEvent, screen, within } from "@testing-library/react";
import { useState } from "react";

import { render } from "@/test-render";
import { PeopleChoice } from "./PeopleChoice";

afterEach(cleanup);

const names = ["Andi", "Dewi"];

function Picker() {
  const [value, setValue] = useState<Record<string, number>>({});
  const faces = [
    { face_id: 0, seconds: 12, image: "/face-0.jpg" },
    { face_id: 3, seconds: 12, image: "/face-3.jpg" },
  ];
  return <PeopleChoice people={{ names, faces }} value={value} onChange={setValue} />;
}

test("renders the fieldset, help line, and 80 px pictures with distinct screen-reader labels", () => {
  render(<Picker />);
  expect(screen.getByRole("group", { name: "Who is who?" })).toBeTruthy();
  expect(screen.getByText("The picture you choose appears in the video when the voice says the name. Choose No picture if you are not sure.")).toBeTruthy();

  const andi = within(screen.getByRole("radiogroup", { name: "Andi" }));
  const first = andi.getByRole("radio", { name: "Face 1, 12 s on screen" });
  const second = andi.getByRole("radio", { name: "Face 2, 12 s on screen" });
  expect(first).toBeTruthy();
  expect(second).toBeTruthy();
  expect(first.closest("label")?.querySelector("img")?.className).toContain("size-20");
});

test("a face moves between names, marks the selected tile, and can be cleared", () => {
  render(<Picker />);
  const andi = within(screen.getByRole("radiogroup", { name: "Andi" }));
  const dewi = within(screen.getByRole("radiogroup", { name: "Dewi" }));
  const face = { name: "Face 1, 12 s on screen" };
  const none = { name: "No picture", checked: true };

  expect(andi.getByRole("radio", none)).toBeTruthy();
  const andiFace = andi.getByRole("radio", face);
  expect(andiFace.closest("label")?.querySelector("svg")).toBeNull();

  fireEvent.click(andiFace);
  expect(andi.getByRole("radio", { ...face, checked: true })).toBeTruthy();
  expect(andiFace.closest("label")?.querySelector("svg")).not.toBeNull();

  fireEvent.click(dewi.getByRole("radio", face));
  expect(andi.getByRole("radio", none)).toBeTruthy();
  expect(andiFace.closest("label")?.querySelector("svg")).toBeNull();
  expect(dewi.getByRole("radio", { ...face, checked: true })).toBeTruthy();

  fireEvent.click(dewi.getByRole("radio", { name: "No picture" }));
  expect(dewi.getByRole("radio", none)).toBeTruthy();
});

test("a story that shows nobody clearly says so", () => {
  render(<PeopleChoice people={{ names, faces: [] }} value={{}} onChange={() => undefined} />);
  expect(screen.getByText("Nobody in this story is seen clearly enough for a picture.")).toBeTruthy();
  expect(screen.queryByRole("radio")).toBeNull();
});

test("while faces load, explain what approving now does", () => {
  render(<PeopleChoice people={{ names, faces: null }} value={{}} onChange={() => {}} />);
  expect(screen.getByRole("status").textContent).toMatch(/looking for faces.*approve now.*nobody/i);
  expect(screen.queryByRole("radio")).toBeNull();
});

test("speaks Indonesian for both ready and loading states", () => {
  const { rerender } = render(
    <PeopleChoice people={{ names: ["Andi"], faces: [{ face_id: 1, seconds: 8, image: "/f.jpg" }] }} value={{}} onChange={() => {}} />,
    { locale: "id" },
  );
  expect(screen.getByRole("group", { name: "Ini siapa saja?" })).toBeTruthy();
  expect(screen.getByText("Gambar yang dipilih muncul di video saat namanya disebut. Kalau ragu, pilih Tanpa foto.")).toBeTruthy();
  expect(screen.getByRole("radio", { name: "Tanpa foto", checked: true })).toBeTruthy();
  expect(screen.getByRole("radio", { name: "Wajah 1, 8 detik di layar" })).toBeTruthy();

  rerender(<PeopleChoice people={{ names: ["Andi"], faces: null }} value={{}} onChange={() => {}} />);
  expect(screen.getByRole("status").textContent).toContain("tidak ada orang yang muncul");
});
