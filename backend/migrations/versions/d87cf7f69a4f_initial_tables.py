"""initial tables

Revision ID: d87cf7f69a4f
Revises: 
Create Date: 2026-03-13 19:21:25.633532

"""
from typing import Sequence, Union
import sqlmodel
from alembic import op
import sqlalchemy as sa


revision: str = 'd87cf7f69a4f'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('store',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('shop_domain', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('access_token', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_store_shop_domain'), 'store', ['shop_domain'], unique=True)
    op.create_table('product',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('store_id', sa.Integer(), nullable=False),
    sa.Column('shopify_product_id', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('title', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('total_inventory', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['store_id'], ['store.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_product_shopify_product_id'), 'product', ['shopify_product_id'], unique=True)
    op.create_index(op.f('ix_product_store_id'), 'product', ['store_id'], unique=False)
    op.create_table('variant',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('shopify_variant_id', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('inventory_item_id', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('title', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('sku', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('inventory_quantity', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['product_id'], ['product.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_variant_inventory_item_id'), 'variant', ['inventory_item_id'], unique=False)
    op.create_index(op.f('ix_variant_product_id'), 'variant', ['product_id'], unique=False)
    op.create_index(op.f('ix_variant_shopify_variant_id'), 'variant', ['shopify_variant_id'], unique=True)
    op.create_table('inventoryhistory',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('variant_id', sa.Integer(), nullable=False),
    sa.Column('sku', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('quantity_before', sa.Integer(), nullable=False),
    sa.Column('quantity_after', sa.Integer(), nullable=False),
    sa.Column('changed_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['variant_id'], ['variant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_inventoryhistory_variant_id'), 'inventoryhistory', ['variant_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_inventoryhistory_variant_id'), table_name='inventoryhistory')
    op.drop_table('inventoryhistory')
    op.drop_index(op.f('ix_variant_shopify_variant_id'), table_name='variant')
    op.drop_index(op.f('ix_variant_product_id'), table_name='variant')
    op.drop_index(op.f('ix_variant_inventory_item_id'), table_name='variant')
    op.drop_table('variant')
    op.drop_index(op.f('ix_product_store_id'), table_name='product')
    op.drop_index(op.f('ix_product_shopify_product_id'), table_name='product')
    op.drop_table('product')
    op.drop_index(op.f('ix_store_shop_domain'), table_name='store')
    op.drop_table('store')
