from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import Bottleneck, BottleneckCreate, BottleneckUpdate, TopicCategory
from app.models.tables import BottleneckTable

DEFAULTS = [
    BottleneckCreate(
        name="Colombia GMF / 4x1000 impact on wallet movements",
        description=(
            "Impacto del GMF (4x1000) en recargas, retiros, dispersión, tarjetas prepago y movimientos de wallets."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "DIAN GMF 4x1000 depositos electronicos Colombia",
            "4x1000 billeteras digitales Colombia",
            "Estatuto Tributario articulo 879 GMF exenciones",
            "Ley 2277 2022 4x1000 cuentas exentas",
        ],
        arxiv_categories=[],
    ),
    BottleneckCreate(
        name="Colombia GMF exemption infrastructure and account marking",
        description=(
            "Complejidad operativa para marcar cuentas exentas, evitar cobros errados y soportar conciliacion tributaria."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "exencion 4x1000 cuenta marcada Colombia",
            "DIAN GMF cuenta exenta depositos electronicos",
            "Ministerio de Hacienda 4x1000 implementacion sistema informacion",
            "entidades financieras implementacion exencion GMF",
        ],
        arxiv_categories=[],
    ),
    BottleneckCreate(
        name="Colombia payment aggregator vs acquiring regulatory boundary",
        description=(
            "Limites entre pasarela, agregador, adquirente y manejo de recursos para no caer en actividad regulada."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "agregador de pagos Colombia regulacion",
            "pasarela agregador adquirente Superfinanciera Colombia",
            "sistema de pago de bajo valor Colombia agregadores",
            "dispersion de pagos regulacion Colombia",
        ],
        arxiv_categories=[],
    ),
    BottleneckCreate(
        name="Colombia funds custody and public deposit-taking risk",
        description=(
            "Riesgo de que saldos wallet o bolsillos se interpreten como captacion o administracion de recursos del publico."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "captacion masiva y habitual Colombia fintech wallet",
            "administracion de recursos del publico fintech Colombia",
            "depositos electronicos regulacion Colombia SEDPE",
            "wallet saldo usuarios regulacion Colombia",
        ],
        arxiv_categories=[],
    ),
    BottleneckCreate(
        name="Colombia Bre-B and instant payments interoperability",
        description=(
            "Impacto de pagos inmediatos interoperables en wallets, recargas, retiros y experiencia de usuario."
        ),
        category=TopicCategory.fintech,
        search_keywords=[
            "Bre-B Banco de la Republica Colombia pagos inmediatos",
            "pagos inmediatos interoperables Colombia fintech",
            "interoperabilidad pagos Colombia fintech wallets",
            "open finance pagos inmediatos Colombia",
        ],
        arxiv_categories=["q-fin.TR"],
    ),
    BottleneckCreate(
        name="LatAm country-by-country wallet tax friction",
        description=(
            "Impacto de impuestos transaccionales (GMF/ITF/IOF y similares) en unit economics de wallets por pais."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "financial transaction tax Latin America fintech wallets",
            "ITF Peru fintech wallets",
            "IOF Brazil fintech payments",
            "tax on digital wallets Latin America",
        ],
        arxiv_categories=["q-fin.RM", "econ.GN"],
    ),
    BottleneckCreate(
        name="Stablecoin VASP and AML/CFT compliance in LatAm",
        description=(
            "Riesgo de operar USDT/USDC sin trazabilidad, screening, travel rule y controles AML/CFT robustos."
        ),
        category=TopicCategory.regulatory,
        search_keywords=[
            "VASP regulation Latin America AML CFT",
            "stablecoin AML compliance Latin America",
            "FATF Travel Rule crypto Latin America",
            "stablecoin payments AML CFT regulation",
        ],
        arxiv_categories=["q-fin.RM", "cs.CR"],
    ),
    BottleneckCreate(
        name="On-chain and off-chain reconciliation for stablecoin flows",
        description=(
            "Dificultad de conciliar movimientos on-chain con bancos, exchanges y proveedores OTC."
        ),
        category=TopicCategory.fintech,
        search_keywords=[
            "stablecoin reconciliation on chain off chain",
            "treasury reconciliation stablecoins banks exchanges",
            "USDT TRC20 reconciliation fintech",
            "bank exchange wallet reconciliation",
        ],
        arxiv_categories=["q-fin.TR", "cs.DB", "cs.CR"],
    ),
    BottleneckCreate(
        name="Account takeover risk in wallets and merchant accounts",
        description=(
            "Riesgo de toma de cuentas por phishing, SIM swap e ingenieria social en cuentas de wallet o comercio."
        ),
        category=TopicCategory.technology,
        search_keywords=[
            "account takeover fintech wallets Latin America",
            "SIM swap fraud fintech wallets",
            "phishing digital wallets LatAm",
            "wallet fraud prevention account takeover",
        ],
        arxiv_categories=["cs.CR"],
    ),
    BottleneckCreate(
        name="API security and payout infrastructure abuse",
        description=(
            "Abuso de APIs de dispersion, callbacks y webhooks por firmas debiles, replay attacks o idempotencia deficiente."
        ),
        category=TopicCategory.technology,
        search_keywords=[
            "API security payments fintech",
            "webhook security payment platforms",
            "replay attack fintech API",
            "mass payout API abuse",
        ],
        arxiv_categories=["cs.CR", "cs.SE"],
    ),
    BottleneckCreate(
        name="COD cashflow delay and advance financing risk",
        description=(
            "Riesgo de anticipar fondos antes de conciliacion definitiva en flujos contraentrega y devoluciones."
        ),
        category=TopicCategory.fintech,
        search_keywords=[
            "cash on delivery settlement delay ecommerce Latin America",
            "COD financing ecommerce merchants",
            "cash on delivery reconciliation logistics fintech",
            "working capital ecommerce sellers LatAm",
        ],
        arxiv_categories=["q-fin.TR", "q-fin.RM", "econ.EM"],
    ),
    BottleneckCreate(
        name="Multi-country payout traceability and failed payment recovery",
        description=(
            "Rastreo de pagos masivos por pais/estado y recuperacion de fallidos, reversos y reintentos."
        ),
        category=TopicCategory.fintech,
        search_keywords=[
            "mass payout reconciliation Latin America",
            "failed payment recovery fintech",
            "enterprise payouts traceability",
            "payment status reconciliation API",
        ],
        arxiv_categories=["q-fin.TR"],
    ),
]


def _row_to_schema(row: BottleneckTable) -> Bottleneck:
    return Bottleneck(
        id=row.id,
        name=row.name,
        description=row.description,
        category=TopicCategory(row.category),
        search_keywords=list(row.search_keywords),
        arxiv_categories=list(row.arxiv_categories),
        is_active=row.is_active,
        created_at=row.created_at,
    )


async def seed_defaults(session: AsyncSession) -> None:
    result = await session.execute(select(BottleneckTable.name))
    existing_names = set(result.scalars().all())
    inserted = False
    for item in DEFAULTS:
        if item.name in existing_names:
            continue
        row = BottleneckTable(
            id=uuid4().hex[:12],
            name=item.name,
            description=item.description,
            category=item.category.value,
            search_keywords=item.search_keywords,
            arxiv_categories=item.arxiv_categories,
        )
        session.add(row)
        inserted = True
    if inserted:
        await session.commit()


async def list_bottlenecks(session: AsyncSession, *, active_only: bool = False) -> list[Bottleneck]:
    stmt = select(BottleneckTable).order_by(BottleneckTable.created_at)
    if active_only:
        stmt = stmt.where(BottleneckTable.is_active.is_(True))
    result = await session.execute(stmt)
    return [_row_to_schema(row) for row in result.scalars().all()]


async def get_bottleneck(session: AsyncSession, *, bottleneck_id: str) -> Bottleneck | None:
    row = await session.get(BottleneckTable, bottleneck_id)
    if not row:
        return None
    return _row_to_schema(row)


async def create_bottleneck(session: AsyncSession, *, payload: BottleneckCreate) -> Bottleneck:
    row = BottleneckTable(
        id=uuid4().hex[:12],
        name=payload.name,
        description=payload.description,
        category=payload.category.value,
        search_keywords=payload.search_keywords,
        arxiv_categories=payload.arxiv_categories,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return _row_to_schema(row)


async def update_bottleneck(session: AsyncSession, *, bottleneck_id: str, payload: BottleneckUpdate) -> Bottleneck | None:
    row = await session.get(BottleneckTable, bottleneck_id)
    if not row:
        return None
    updates = payload.model_dump(exclude_unset=True)
    if "category" in updates and updates["category"] is not None:
        updates["category"] = updates["category"].value
    for key, value in updates.items():
        setattr(row, key, value)
    await session.commit()
    await session.refresh(row)
    return _row_to_schema(row)


async def delete_bottleneck(session: AsyncSession, *, bottleneck_id: str) -> bool:
    row = await session.get(BottleneckTable, bottleneck_id)
    if not row:
        return False
    await session.delete(row)
    await session.commit()
    return True
