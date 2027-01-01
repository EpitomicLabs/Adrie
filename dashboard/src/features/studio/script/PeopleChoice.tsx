import { Check } from "lucide-react";
import { useId } from "react";

import type { NarrationState } from "@/api/control-plane";
import { PlainInput } from "@/components/ui/plain";
import { useLocale } from "@/lib/locale";
import { cn } from "@/lib/utils";

type Props = {
  people: NonNullable<NarrationState["people"]>;
  value: Record<string, number>;
  onChange: (value: Record<string, number>) => void;
};

const TILE =
  "relative flex cursor-pointer items-center justify-center rounded-lg border border-hairline bg-surface hover:bg-raised has-checked:border-copper has-checked:bg-raised has-focus-visible:outline-2 has-focus-visible:outline-copper";

export function PeopleChoice({ people: { names, faces }, value, onChange }: Props) {
  const { t } = useLocale();
  const id = useId();
  if (!faces) return <p role="status" className="text-xs text-muted-ink">{t("studio.narration.people.loading")}</p>;
  if (!names.length) return null;
  if (!faces.length) return <p className="text-xs text-muted-ink">{t("studio.narration.people.empty")}</p>;

  function choose(name: string, faceId?: number) {
    const next = Object.fromEntries(Object.entries(value).filter(([person, face]) => person !== name && face !== faceId));
    onChange(faceId === undefined ? next : { ...next, [name]: faceId });
  }

  return (
    <fieldset className="flex min-w-0 flex-col gap-2 text-xs">
      <legend className="mb-1 text-xs font-medium text-muted-ink">{t("studio.narration.people.title")}</legend>
      <p className="text-muted-ink">{t("studio.narration.people.help")}</p>
      {names.map((name, index) => {
        const nameId = `${id}-name-${index}`;
        return (
          <div key={name} role="radiogroup" aria-labelledby={nameId} className="flex flex-wrap items-stretch gap-1.5">
            <span id={nameId} className="w-full font-medium text-ink">{name}</span>
            {[null, ...faces].map((face, position) => {
              const selected = value[name] === face?.face_id;
              return (
                <label
                  key={face?.face_id ?? "none"}
                  className={cn(TILE, face ? "p-1.5" : "px-2.5 py-2 text-ink")}
                >
                  <PlainInput
                    type="radio"
                    name={`${id}-${index}`}
                    value={face ? String(face.face_id) : "none"}
                    checked={selected}
                    onChange={() => choose(name, face?.face_id)}
                    className="sr-only"
                  />
                  {face ? (
                    <>
                      {selected && (
                        <span aria-hidden="true" className="absolute top-1 right-1 rounded-full bg-primary p-0.5 text-primary-foreground">
                          <Check className="size-3" />
                        </span>
                      )}
                      <img src={face.image} alt="" className="size-20 rounded-md bg-well object-cover" />
                      <span className="sr-only">
                        {t("studio.narration.people.face", { n: position, seconds: face.seconds })}
                      </span>
                    </>
                  ) : (
                    t("studio.narration.people.none")
                  )}
                </label>
              );
            })}
          </div>
        );
      })}
    </fieldset>
  );
}
