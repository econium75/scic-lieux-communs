import { cookies } from "next/headers";
import { definirFournisseurJetonServeur } from "./api";

// Importé une fois par app/layout.tsx : les appels API faits pendant le rendu côté serveur
// reprennent le jeton de l'utilisateur (cookie scic_token posé à la connexion).
definirFournisseurJetonServeur(() => cookies().get("scic_token")?.value ?? null);
