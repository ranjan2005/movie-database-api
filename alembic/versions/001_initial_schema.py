"""Initial schema — creates all tables

Revision ID: 001
Revises:
Create Date: 2026-05-20
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── movies ──────────────────────────────────────────────────────────────
    op.create_table(
        'movies',
        sa.Column('id',              sa.Integer(),              nullable=False),
        sa.Column('title',           sa.String(255),            nullable=False),
        sa.Column('release_year',    sa.Integer(),              nullable=False),
        sa.Column('genres',          postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('plot_summary',    sa.Text(),                 nullable=True),
        sa.Column('runtime_minutes', sa.Integer(),              nullable=True),
        sa.Column('language',        sa.String(100),            nullable=True),
        sa.Column('certificate',     sa.String(10),             nullable=True),
        sa.Column('avg_rating',      sa.Numeric(4, 2),          nullable=True, server_default='0.0'),
        sa.Column('rating_count',    sa.Integer(),              nullable=True, server_default='0'),
        sa.Column('created_at',      sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.CheckConstraint("certificate IN ('U', 'UA', 'A')", name='ck_movie_certificate'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_movies_id',    'movies', ['id'],    unique=False)
    op.create_index('ix_movies_title', 'movies', ['title'], unique=False)

    # ── people ──────────────────────────────────────────────────────────────
    op.create_table(
        'people',
        sa.Column('id',         sa.Integer(),              nullable=False),
        sa.Column('name',       sa.String(255),            nullable=False),
        sa.Column('birth_year', sa.Integer(),              nullable=True),
        sa.Column('bio',        sa.Text(),                 nullable=True),
        sa.Column('photo_url',  sa.Text(),                 nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_people_id',   'people', ['id'],   unique=False)
    op.create_index('ix_people_name', 'people', ['name'], unique=False)

    # ── users ────────────────────────────────────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id',         sa.Integer(),              nullable=False),
        sa.Column('username',   sa.String(100),            nullable=False),
        sa.Column('email',      sa.String(255),            nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username', name='uq_users_username'),
        sa.UniqueConstraint('email',    name='uq_users_email'),
    )
    op.create_index('ix_users_id',       'users', ['id'],       unique=False)
    op.create_index('ix_users_username', 'users', ['username'], unique=True)

    # ── credits ──────────────────────────────────────────────────────────────
    op.create_table(
        'credits',
        sa.Column('id',             sa.Integer(), nullable=False),
        sa.Column('movie_id',       sa.Integer(), nullable=False),
        sa.Column('person_id',      sa.Integer(), nullable=False),
        sa.Column('role',           sa.String(50), nullable=False),
        sa.Column('character_name', sa.String(255), nullable=True),
        sa.CheckConstraint(
            "role IN ('actor','director','writer','cinematographer','music_director')",
            name='ck_credit_role'
        ),
        sa.ForeignKeyConstraint(['movie_id'],  ['movies.id'],  ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['person_id'], ['people.id'],  ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('movie_id', 'person_id', 'role', name='uq_credit_movie_person_role'),
    )

    # ── ratings ──────────────────────────────────────────────────────────────
    op.create_table(
        'ratings',
        sa.Column('id',         sa.Integer(),              nullable=False),
        sa.Column('user_id',    sa.Integer(),              nullable=False),
        sa.Column('movie_id',   sa.Integer(),              nullable=False),
        sa.Column('score',      sa.Integer(),              nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.CheckConstraint('score >= 1 AND score <= 10', name='ck_rating_score_range'),
        sa.ForeignKeyConstraint(['user_id'],  ['users.id'],  ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['movie_id'], ['movies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'movie_id', name='uq_rating_user_movie'),
    )
    op.create_index('ix_ratings_id',       'ratings', ['id'],       unique=False)
    op.create_index('ix_ratings_movie_id', 'ratings', ['movie_id'], unique=False)

    # ── reviews ──────────────────────────────────────────────────────────────
    op.create_table(
        'reviews',
        sa.Column('id',            sa.Integer(),              nullable=False),
        sa.Column('user_id',       sa.Integer(),              nullable=False),
        sa.Column('movie_id',      sa.Integer(),              nullable=False),
        sa.Column('review_text',   sa.Text(),                 nullable=False),
        sa.Column('helpful_votes', sa.Integer(),              server_default='0'),
        sa.Column('created_at',    sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.Column('updated_at',    sa.DateTime(timezone=True),server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'],  ['users.id'],  ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['movie_id'], ['movies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'movie_id', name='uq_review_user_movie'),
    )
    op.create_index('ix_reviews_id',       'reviews', ['id'],       unique=False)
    op.create_index('ix_reviews_movie_id', 'reviews', ['movie_id'], unique=False)


def downgrade() -> None:
    op.drop_table('reviews')
    op.drop_table('ratings')
    op.drop_table('credits')
    op.drop_table('users')
    op.drop_table('people')
    op.drop_table('movies')
