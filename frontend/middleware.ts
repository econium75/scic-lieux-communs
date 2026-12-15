import { NextResponse, type NextRequest } from "next/server";

// Les appels /api/* sont relayés au backend par les réécritures de next.config.mjs.
// Sans ce middleware, le backend ne voit que l'adresse du serveur Next : on lui transmet
// l'adresse du visiteur telle que le proxy de Railway l'a vue (X-Forwarded-For, premier élément).
export function middleware(request: NextRequest) {
  const chaine = request.headers.get("x-forwarded-for") || "";
  const ip = chaine.split(",")[0].trim() || request.headers.get("x-real-ip") || request.ip || "";
  if (!ip) return NextResponse.next();
  const headers = new Headers(request.headers);
  headers.set("x-forwarded-for", ip);
  headers.set("x-teo-client-ip", ip);
  return NextResponse.next({ request: { headers } });
}

export const config = { matcher: "/api/:path*" };
