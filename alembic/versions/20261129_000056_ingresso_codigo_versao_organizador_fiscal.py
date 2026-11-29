"""ingressos.codigo_versao (repasse troca o código); usuarios — identificação fiscal do organizador."""

from alembic import op
import sqlalchemy as sa

revision = "20261129_000056"
down_revision = "20261128_000055"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ingressos", sa.Column("codigo_versao", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("usuarios", sa.Column("fiscal_documento", sa.String(14), nullable=True))
    op.add_column("usuarios", sa.Column("fiscal_nome", sa.String(200), nullable=True))
    op.add_column("usuarios", sa.Column("fiscal_endereco", sa.String(300), nullable=True))


def downgrade() -> None:
    op.drop_column("usuarios", "fiscal_endereco")
    op.drop_column("usuarios", "fiscal_nome")
    op.drop_column("usuarios", "fiscal_documento")
    op.drop_column("ingressos", "codigo_versao")
