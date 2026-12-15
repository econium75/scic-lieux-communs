"use client";
import { useState } from "react";
import { telecharger } from "@/lib/collab";

/** Remplace un lien <a href="/api/..."> : l'API exige le jeton, qu'un lien nu n'envoie pas. */
export function LienTelechargement({
  href,
  nom,
  className,
  title,
  children,
}: {
  href: string;
  nom: string;
  className?: string;
  title?: string;
  children: React.ReactNode;
}) {
  const [etat, setEtat] = useState<"" | "en cours" | "erreur">("");
  return (
    <button
      type="button"
      onClick={async () => {
        setEtat("en cours");
        try {
          await telecharger(href, nom);
          setEtat("");
        } catch {
          setEtat("erreur");
        }
      }}
      className={className}
      title={etat === "erreur" ? "Téléchargement impossible : reconnectez-vous" : title}
      disabled={etat === "en cours"}
    >
      {children}
    </button>
  );
}
