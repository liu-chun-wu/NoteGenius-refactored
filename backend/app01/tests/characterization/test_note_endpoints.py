"""Characterization tests for existing, already-correct note behavior.

These are test-infrastructure evidence written by the operator. They are not
agent-generated formal tests and do not count as TDD cycles.
"""
import pytest
from rest_framework.test import APIClient

from app01.models import Note, Tag, User


def make_user(username):
    return User.objects.create(
        username=username, email=f"{username}@example.test", password="secret123"
    )


def client_for(user):
    client = APIClient()
    session = client.session
    session["user_id"] = user.pk
    session.save()
    return client


@pytest.mark.django_db
def test_owner_lists_only_own_notes():
    owner = make_user("char_owner")
    other = make_user("char_other")
    own = Note.objects.create(user=owner, title="own note", content="a")
    Note.objects.create(user=other, title="other note", content="b")

    response = client_for(owner).get("/api/notes/")

    assert response.status_code == 200
    ids = [item["id"] for item in response.json()]
    assert ids == [own.pk]


@pytest.mark.django_db
def test_create_note_persists_note_and_tags_for_session_user():
    owner = make_user("char_creator")
    before = Note.objects.count()

    response = client_for(owner).post(
        "/api/notes/",
        # The current API requires a user field; perform_create then replaces
        # it with the session user.
        {
            "user": owner.pk,
            "title": "created",
            "content": "body",
            "tag_names": ["work", "todo"],
        },
        format="json",
    )

    assert response.status_code == 201
    assert Note.objects.count() == before + 1
    note = Note.objects.get(pk=response.json()["id"])
    assert note.user_id == owner.pk
    assert sorted(t.name for t in note.tags.all()) == ["todo", "work"]
    assert Tag.objects.filter(user=owner).count() == 2


@pytest.mark.django_db
def test_anonymous_note_list_is_empty():
    owner = make_user("char_hidden")
    Note.objects.create(user=owner, title="hidden", content="c")

    response = APIClient().get("/api/notes/")

    assert response.status_code == 200
    assert response.json() == []
