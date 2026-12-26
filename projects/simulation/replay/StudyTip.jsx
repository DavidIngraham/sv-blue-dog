import React, { createContext, useContext } from "react";

// The private fixture retains readable notes. In the workstation each note
// uses the same hover, focus and tap tooltip service as the other instruments.
export const Docked = createContext(false);
export function StudyTip({ label, children }) {
  const docked = useContext(Docked);
  if (!docked) return <span style={{ display: "block" }}>{children}</span>;
  const text = React.Children.toArray(children)
    .join("")
    .replace(/\s+/g, " ")
    .trim();
  return (
    <button
      type="button"
      className="trial-tip"
      data-tip={text}
      aria-label={label + " · " + text}
    >
      {label} ⓘ
    </button>
  );
}
