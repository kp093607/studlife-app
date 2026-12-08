import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import OneTimeToken, User
from apps.institutions.models import Department, Institution


@pytest.mark.django_db
class TestAuthAndObjectPermissions:
    def setup_method(self):
        self.client = APIClient()

    def test_register_login_refresh_logout_and_lockout(self):
        resp = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "alice@studlife.edu",
                "full_name": "Alice Student",
                "password": "StrongPassword!123",
                "confirm_password": "StrongPassword!123",
                "department_name": "Computer Science",
                "course_name": "B.Tech CSE",
                "semester_number": 4,
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["user"]["role"] == "student"
        access = resp.data["tokens"]["access"]
        refresh = resp.data["tokens"]["refresh"]

        # Refresh rotation works
        r2 = self.client.post("/api/v1/auth/refresh/", {"refresh": refresh}, format="json")
        assert r2.status_code == 200
        assert "access" in r2.data

        # Logout blacklists refresh
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        out = self.client.post("/api/v1/auth/logout/", {"refresh": r2.data.get("refresh", refresh)}, format="json")
        assert out.status_code == 200

        # Brute-force protection after 5 failed attempts
        self.client.credentials()
        for _ in range(5):
            fail = self.client.post(
                "/api/v1/auth/login/",
                {"email": "alice@studlife.edu", "password": "WrongPassword999"},
                format="json",
            )
            assert fail.status_code == 401

        locked = self.client.post(
            "/api/v1/auth/login/",
            {"email": "alice@studlife.edu", "password": "StrongPassword!123"},
            format="json",
        )
        assert locked.status_code == 429

    def test_password_reset_flow(self):
        user = User.objects.create_user(email="reset@studlife.edu", password="OldPassword!123", full_name="Reset User")
        resp = self.client.post("/api/v1/auth/forgot-password/", {"email": "reset@studlife.edu"}, format="json")
        assert resp.status_code == 200
        raw_token, _ = OneTimeToken.issue(user, "password_reset", ttl_minutes=30)
        res = self.client.post(
            "/api/v1/auth/reset-password/",
            {"token": raw_token, "new_password": "NewStrongPassword!456"},
            format="json",
        )
        assert res.status_code == 200
        login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "reset@studlife.edu", "password": "NewStrongPassword!456"},
            format="json",
        )
        assert login.status_code == 200

    def test_object_level_isolation_between_students(self):
        u1 = User.objects.create_user(email="s1@studlife.edu", password="StrongPassword!123", full_name="Student One")
        u2 = User.objects.create_user(email="s2@studlife.edu", password="StrongPassword!123", full_name="Student Two")

        c1 = APIClient()
        c1.force_authenticate(user=u1)
        note_resp = c1.post("/api/v1/notes/items/", {"title": "Private Note", "content_html": "<p>Secret</p>"}, format="json")
        assert note_resp.status_code == 201
        note_id = note_resp.data["id"]

        group_resp = c1.post("/api/v1/groups/", {"name": "Private Group", "is_public": False}, format="json")
        assert group_resp.status_code == 201
        group_id = group_resp.data["id"]

        c2 = APIClient()
        c2.force_authenticate(user=u2)
        assert c2.get(f"/api/v1/notes/items/{note_id}/").status_code == 404
        assert c2.get(f"/api/v1/groups/{group_id}/messages/").status_code in (403, 404)

        # Verify non-owners cannot modify public groups or approved library materials
        pub_group = c1.post("/api/v1/groups/", {"name": "Public Group", "is_public": True}, format="json")
        assert pub_group.status_code == 201
        assert c2.patch(f"/api/v1/groups/{pub_group.data['id']}/", {"name": "Hijacked"}, format="json").status_code == 403
        assert c2.delete(f"/api/v1/groups/{pub_group.data['id']}/").status_code == 403

        teacher = User.objects.create_user(email="t_iso@studlife.edu", password="StrongPassword!123", full_name="Prof", role="teacher")
        ct = APIClient()
        ct.force_authenticate(user=teacher)
        mat = ct.post("/api/v1/library/materials/", {"title": "Teacher Notes", "subject_name": "CS"}, format="json")
        assert mat.status_code == 201
        assert c2.patch(f"/api/v1/library/materials/{mat.data['id']}/", {"title": "Tampered"}, format="json").status_code == 403

    def test_institution_admin_scoping(self):
        inst1 = Institution.objects.create(name="Alpha Tech", code="ALPHA")
        inst2 = Institution.objects.create(name="Beta Tech", code="BETA")
        admin1 = User.objects.create_user(
            email="admin1@alpha.edu", password="StrongPassword!123", full_name="Admin 1",
            role="institution_admin", institution=inst1,
        )
        c = APIClient()
        c.force_authenticate(user=admin1)
        # Cannot create department for inst2
        bad = c.post(
            "/api/v1/institutions/departments/",
            {"institution": str(inst2.id), "name": "Physics", "code": "PHY"},
            format="json",
        )
        assert bad.status_code == 403
        # Can create department for inst1
        ok = c.post(
            "/api/v1/institutions/departments/",
            {"institution": str(inst1.id), "name": "Computer Science", "code": "CSE"},
            format="json",
        )
        assert ok.status_code == 201
        assert Department.objects.filter(institution=inst1).count() == 1
