"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create signals table
    op.create_table('signals',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('symbol', sa.String(length=100), nullable=False),
        sa.Column('instrument_type', sa.String(length=20), nullable=False),
        sa.Column('underlying', sa.String(length=50), nullable=False),
        sa.Column('expiry', sa.String(length=20), nullable=True),
        sa.Column('strike', sa.Float(), nullable=True),
        sa.Column('option_type', sa.String(length=5), nullable=True),
        sa.Column('action', sa.String(length=10), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=False),
        sa.Column('predicted_profit_percent', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('target_percent', sa.Float(), nullable=True),
        sa.Column('stop_loss_percent', sa.Float(), nullable=True),
        sa.Column('reason_tags', sa.JSON(), nullable=True),
        sa.Column('model_version', sa.String(length=20), nullable=True),
        sa.Column('risk_score', sa.Float(), nullable=True),
        sa.Column('backtest_expectancy', sa.Float(), nullable=True),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('open_interest', sa.Integer(), nullable=True),
        sa.Column('implied_volatility', sa.Float(), nullable=True),
        sa.Column('change_percent', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_signals_timestamp'), 'signals', ['timestamp'], unique=False)
    op.create_index(op.f('ix_signals_symbol'), 'signals', ['symbol'], unique=False)

    # Create option_data table
    op.create_table('option_data',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('symbol', sa.String(length=100), nullable=False),
        sa.Column('underlying', sa.String(length=50), nullable=False),
        sa.Column('strike', sa.Float(), nullable=False),
        sa.Column('option_type', sa.String(length=5), nullable=False),
        sa.Column('expiry', sa.String(length=20), nullable=False),
        sa.Column('last_price', sa.Float(), nullable=True),
        sa.Column('change', sa.Float(), nullable=True),
        sa.Column('change_percent', sa.Float(), nullable=True),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('open_interest', sa.Integer(), nullable=True),
        sa.Column('implied_volatility', sa.Float(), nullable=True),
        sa.Column('delta', sa.Float(), nullable=True),
        sa.Column('gamma', sa.Float(), nullable=True),
        sa.Column('theta', sa.Float(), nullable=True),
        sa.Column('vega', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_option_data_timestamp'), 'option_data', ['timestamp'], unique=False)
    op.create_index(op.f('ix_option_data_symbol'), 'option_data', ['symbol'], unique=False)

    # Create future_data table
    op.create_table('future_data',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('symbol', sa.String(length=100), nullable=False),
        sa.Column('underlying', sa.String(length=50), nullable=False),
        sa.Column('expiry', sa.String(length=20), nullable=False),
        sa.Column('last_price', sa.Float(), nullable=True),
        sa.Column('change', sa.Float(), nullable=True),
        sa.Column('change_percent', sa.Float(), nullable=True),
        sa.Column('volume', sa.Integer(), nullable=True),
        sa.Column('open_interest', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_future_data_timestamp'), 'future_data', ['timestamp'], unique=False)
    op.create_index(op.f('ix_future_data_symbol'), 'future_data', ['symbol'], unique=False)

    # Create trades table
    op.create_table('trades',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('signal_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('symbol', sa.String(length=100), nullable=False),
        sa.Column('action', sa.String(length=10), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=False),
        sa.Column('exit_price', sa.Float(), nullable=True),
        sa.Column('exit_timestamp', sa.DateTime(), nullable=True),
        sa.Column('pnl', sa.Float(), nullable=True),
        sa.Column('pnl_percent', sa.Float(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('stop_loss', sa.Float(), nullable=True),
        sa.Column('target_price', sa.Float(), nullable=True),
        sa.Column('max_profit', sa.Float(), nullable=True),
        sa.Column('max_loss', sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create backtest_results table
    op.create_table('backtest_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.Column('strategy_name', sa.String(length=100), nullable=False),
        sa.Column('start_date', sa.DateTime(), nullable=False),
        sa.Column('end_date', sa.DateTime(), nullable=False),
        sa.Column('total_trades', sa.Integer(), nullable=True),
        sa.Column('winning_trades', sa.Integer(), nullable=True),
        sa.Column('losing_trades', sa.Integer(), nullable=True),
        sa.Column('win_rate', sa.Float(), nullable=True),
        sa.Column('total_pnl', sa.Float(), nullable=True),
        sa.Column('total_pnl_percent', sa.Float(), nullable=True),
        sa.Column('max_drawdown', sa.Float(), nullable=True),
        sa.Column('sharpe_ratio', sa.Float(), nullable=True),
        sa.Column('avg_profit_per_trade', sa.Float(), nullable=True),
        sa.Column('avg_loss_per_trade', sa.Float(), nullable=True),
        sa.Column('profit_factor', sa.Float(), nullable=True),
        sa.Column('max_consecutive_wins', sa.Integer(), nullable=True),
        sa.Column('max_consecutive_losses', sa.Integer(), nullable=True),
        sa.Column('avg_holding_period', sa.Float(), nullable=True),
        sa.Column('results_data', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_backtest_results_timestamp'), 'backtest_results', ['timestamp'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_backtest_results_timestamp'), table_name='backtest_results')
    op.drop_table('backtest_results')
    op.drop_table('trades')
    op.drop_index(op.f('ix_future_data_symbol'), table_name='future_data')
    op.drop_index(op.f('ix_future_data_timestamp'), table_name='future_data')
    op.drop_table('future_data')
    op.drop_index(op.f('ix_option_data_symbol'), table_name='option_data')
    op.drop_index(op.f('ix_option_data_timestamp'), table_name='option_data')
    op.drop_table('option_data')
    op.drop_index(op.f('ix_signals_symbol'), table_name='signals')
    op.drop_index(op.f('ix_signals_timestamp'), table_name='signals')
    op.drop_table('signals')