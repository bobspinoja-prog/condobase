from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.condominium import Condominium
from app.models.inspection import Inspection
from app.models.inspection_item import InspectionItem
from app.models.irregularity_rule import IrregularityRule
from app.models.notification import Notification
from app.models.user import User
from app.repositories.condominium import CondominiumRepository
from app.repositories.organization import OrganizationRepository
from app.repositories.unit import UnitRepository
from app.repositories.user import UserRepository

DEFAULT_IRREGULARITY_RULES = (
    {
        "category": "Obras",
        "title": "Obra sem autorizacao previa",
        "description": "Execucao de obra ou reforma na unidade sem autorizacao previa da administracao.",
        "base_normativa": "Convencao do condominio e Regimento Interno",
        "origem_normativa": "Regimento Interno",
    },
    {
        "category": "Areas comuns",
        "title": "Materiais em area comum",
        "description": "Armazenamento de materiais de construcao, entulho ou pertences em area comum.",
        "base_normativa": "Regimento Interno",
        "origem_normativa": "Regimento Interno",
    },
    {
        "category": "Estetica",
        "title": "Alteracao visual nao autorizada",
        "description": "Alteracao de fachada, esquadrias ou padrao visual externo sem autorizacao.",
        "base_normativa": "Convencao do condominio",
        "origem_normativa": "Convencao do condominio",
    },
    {
        "category": "Convivencia",
        "title": "Uso irregular ou perturbacao",
        "description": "Uso da unidade ou area comum em desacordo com o regimento, incluindo perturbacao ao sossego.",
        "base_normativa": "Regimento Interno",
        "origem_normativa": "Regimento Interno",
    },
)


def ensure_default_admin(db: Session) -> User | None:
    repository = UserRepository(db)
    email = settings.default_admin_email.casefold()

    organizations = OrganizationRepository(db)
    organization = organizations.get_by_name(settings.default_organization_name)
    if organization is None:
        organization = organizations.create(
            {
                "name": settings.default_organization_name,
                "description": "Organizacao criada automaticamente para desenvolvimento local.",
                "is_active": True,
            }
        )

    existing = repository.get_by_email(email)
    if existing is not None:
        repository.update(
            existing,
            {
                "organization_id": existing.organization_id or organization.id,
                "name": existing.name or "Administrador CondoBase",
                "email": email,
                "hashed_password": hash_password(settings.default_admin_password),
                "role": "admin",
                "is_active": True,
            },
        )
        db.commit()
        db.refresh(existing)
        return existing

    admin = repository.create(
        {
            "organization_id": organization.id,
            "name": "Administrador CondoBase",
            "email": email,
            "hashed_password": hash_password(settings.default_admin_password),
            "role": "admin",
            "is_active": True,
        }
    )
    db.commit()
    db.refresh(admin)
    return admin


def ensure_default_irregularity_rules(db: Session) -> None:
    """Seed a starter irregularity-rule catalog when the table is empty.

    Rules are global (organization_id=None) seed content, not tied to any
    specific org - each org's admin is expected to curate/extend the catalog
    afterward via the Irregularidades screen.
    """
    existing = db.scalars(select(IrregularityRule).limit(1)).first()
    if existing is not None:
        return
    for rule in DEFAULT_IRREGULARITY_RULES:
        db.add(IrregularityRule(**rule, is_active=True))
    db.commit()


DEMO_UNITS = (
    # (condominium key, bloco, lote, status, morador, proprietario, locador, telefone, email)
    ("palmeiras", "A", "01", "ativo", "Maria Souza", "Maria Souza", None, "(16) 99111-0001", "maria.souza@example.com"),
    ("palmeiras", "A", "02", "alugado", "Joao Pereira", "Carlos Lima", "Carlos Lima", "(16) 99111-0002", "joao.pereira@example.com"),
    ("palmeiras", "B", "03", "vazio", None, "Ana Ribeiro", None, None, None),
    ("palmeiras", "B", "04", "em_obra", "Pedro Santos", "Pedro Santos", None, "(16) 99111-0004", "pedro.santos@example.com"),
    ("bela_vista", "1", "101", "ativo", "Fernanda Alves", "Fernanda Alves", None, "(16) 99222-0101", "fernanda.alves@example.com"),
    ("bela_vista", "1", "102", "reservado", None, "Roberto Dias", None, None, None),
    ("bela_vista", "2", "201", "em_revisao", "Camila Nogueira", "Camila Nogueira", None, "(16) 99222-0201", "camila.nogueira@example.com"),
    ("bela_vista", "2", "202", "inativo", None, "Espolio Martins", None, None, None),
)


def ensure_demo_data(db: Session) -> None:
    """Seed example condominiums, units and one sample inspection.

    This project is now a portfolio piece: a freshly cloned/installed copy
    should never open on an empty screen. Seeding only runs when there is
    not a single condominium yet, so it never touches a database that
    already has real or previously-seeded data. All names/emails/phones
    below are fictional (example.com), not tied to any real person or
    company.
    """
    if db.scalars(select(Condominium).limit(1)).first() is not None:
        return

    admin = UserRepository(db).get_by_email(settings.default_admin_email.casefold())
    if admin is None:
        return

    condominiums = CondominiumRepository(db)
    condos = {
        "palmeiras": condominiums.create(
            {
                "organization_id": admin.organization_id,
                "name": "Residencial Jardim das Palmeiras",
                "description": "Condominio residencial de exemplo, com casas e sobrados.",
                "address": "Rua das Palmeiras, 500",
                "city": "Ribeirao Preto",
                "state": "SP",
                "zip_code": "14020-000",
                "phone": "(16) 3333-4444",
                "email": "sindico@jardimdaspalmeiras.example.com",
                "notes": "Dados ficticios criados automaticamente para fins de demonstracao.",
                "is_active": True,
            }
        ),
        "bela_vista": condominiums.create(
            {
                "organization_id": admin.organization_id,
                "name": "Edificio Bela Vista",
                "description": "Condominio vertical de exemplo, com apartamentos.",
                "address": "Avenida Bela Vista, 1200",
                "city": "Ribeirao Preto",
                "state": "SP",
                "zip_code": "14025-100",
                "phone": "(16) 3222-1111",
                "email": "administracao@belavista.example.com",
                "notes": "Dados ficticios criados automaticamente para fins de demonstracao.",
                "is_active": True,
            }
        ),
    }

    units_repo = UnitRepository(db)
    created_units: dict[str, object] = {}
    for condo_key, block, lot, status, resident, owner, landlord, phone, email in DEMO_UNITS:
        unit = units_repo.create(
            {
                "condominium_id": condos[condo_key].id,
                "block_letter": block,
                "lot_number": lot,
                "resident_name": resident,
                "owner_name": owner,
                "landlord_name": landlord,
                "phone": phone,
                "email": email,
                "status": status,
                "notes": "Unidade de exemplo criada automaticamente para demonstracao.",
                "created_by_id": admin.id,
            }
        )
        created_units[f"{condo_key}:{block}-{lot}"] = unit

    db.flush()

    sample_unit = created_units["palmeiras:B-04"]
    rules = db.scalars(select(IrregularityRule).where(IrregularityRule.is_active.is_(True)).limit(2)).all()
    if rules:
        inspection = Inspection(
            unit_id=sample_unit.id,
            unit_snapshot_label=f"{sample_unit.block_letter}-{sample_unit.lot_number}",
            responsible_user_id=admin.id,
            status="notificacao_gerada",
            observations="Fiscalizacao de exemplo gerada automaticamente para demonstrar o modulo.",
            created_by_id=admin.id,
            updated_by_id=admin.id,
        )
        db.add(inspection)
        db.flush()

        for rule in rules:
            db.add(
                InspectionItem(
                    inspection_id=inspection.id,
                    irregularity_rule_id=rule.id,
                    rule_title_snapshot=rule.title,
                    rule_category_snapshot=rule.category,
                    rule_base_normativa_snapshot=rule.base_normativa,
                )
            )

        body_text = "\n\n".join(
            rule.notification_template or f"{rule.title}: {rule.description}" for rule in rules
        )
        db.add(
            Notification(
                inspection_id=inspection.id,
                subject=f"Notificacao de irregularidade - Unidade {sample_unit.block_letter}-{sample_unit.lot_number}",
                body_text=body_text,
                recipient_summary=sample_unit.email or "morador nao informado",
                photo_count=0,
                generated_by_id=admin.id,
            )
        )

    db.commit()
