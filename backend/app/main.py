from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import init_db
from .auth import require_lecture, require_admin
from .routers import (
    operations,
    scenarios,
    referentiels,
    calculs,
    exports,
    audit,
    auth as auth_router,
    rgpd,
    users,
    phases,
    agenda,
    notifications,
    attachments,
    imports,
    simulations,
    documents,
    taches,
    projet,
    accueil,
    projets,
    factures,
    brs,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from .seed import seed_if_empty
    seed_if_empty()
    simulations.seed_simulations()
    projet.seed_planning()
    projets.seed_modeles()
    projets.seed_parcours()
    # Seed users
    from .db import engine
    from sqlmodel import Session
    from .auth import seed_default_users
    with Session(engine) as session:
        seed_default_users(session)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=(
        "API de Téo, outil de la SCIC Faire Commun. "
        "Trois moteurs métier : bilan d'opération (M2), "
        "exploitation locative (M3), commercialisation BRS (M4)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router, prefix="/api/auth", tags=["Auth"])
# Toute autre route de l'API exige un compte actif (rôle lecture au minimum) :
# les contrôles de rôle plus stricts restent déclarés route par route.
PROTEGE = [Depends(require_lecture)]
app.include_router(referentiels.router, prefix="/api/referentiels", tags=["M1 Référentiels"], dependencies=PROTEGE)
app.include_router(operations.router, prefix="/api/operations", tags=["Opérations"], dependencies=PROTEGE)
app.include_router(calculs.router, prefix="/api/calculs", tags=["Moteurs M2/M3/M4"], dependencies=PROTEGE)
app.include_router(scenarios.router, prefix="/api/scenarios", tags=["M5 Scénarios"], dependencies=PROTEGE)
app.include_router(exports.router, prefix="/api/exports", tags=["M6 Exports"], dependencies=PROTEGE)
app.include_router(audit.router, prefix="/api/audit", tags=["M7 Audit"], dependencies=[Depends(require_admin)])  # journal réservé à l'admin (audit E3)
app.include_router(rgpd.router, prefix="/api/rgpd", tags=["RGPD"], dependencies=PROTEGE)
app.include_router(users.router, prefix="/api/users", tags=["Users"], dependencies=PROTEGE)
app.include_router(phases.router, prefix="/api/phases", tags=["Phases"], dependencies=PROTEGE)
app.include_router(agenda.router, prefix="/api/agenda", tags=["Agenda"], dependencies=PROTEGE)
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"], dependencies=PROTEGE)
app.include_router(attachments.router, prefix="/api/attachments", tags=["Pièces jointes"], dependencies=PROTEGE)
app.include_router(imports.router, prefix="/api/imports", tags=["Imports batch"], dependencies=PROTEGE)
app.include_router(simulations.router, prefix="/api/simulations", tags=["Simulateur 8 onglets"], dependencies=PROTEGE)
app.include_router(documents.router, prefix="/api/documents", tags=["Porte-documents"], dependencies=PROTEGE)
app.include_router(taches.router, prefix="/api/taches", tags=["Tâches"], dependencies=PROTEGE)
app.include_router(projet.router, prefix="/api/projet", tags=["Suivi des opérations"], dependencies=PROTEGE)
app.include_router(accueil.router, prefix="/api/accueil", tags=["Ma journée"], dependencies=PROTEGE)
app.include_router(projets.router, prefix="/api/projets", tags=["Suivi des projets"], dependencies=PROTEGE)
app.include_router(factures.router, prefix="/api/factures", tags=["Facturation"], dependencies=PROTEGE)
app.include_router(brs.router, prefix="/api/brs", tags=["Commercialisation BRS"], dependencies=PROTEGE)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": settings.version}
