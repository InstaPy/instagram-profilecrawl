import json
import os
import tempfile
import unittest
import zipfile

from util.instagram_export_audit import build_audit


class InstagramExportAuditTests(unittest.TestCase):
    def _write_json(self, root, path, value):
        full_path = os.path.join(root, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as output:
            json.dump(value, output)

    def test_reads_export_categories_and_calculates_relationship_overlap(self):
        with tempfile.TemporaryDirectory() as export:
            self._write_json(
                export,
                "connections/followers_and_following/followers_1.json",
                [{"string_list_data": [{"value": "alice"}]}],
            )
            self._write_json(
                export,
                "connections/followers_and_following/following.json",
                {
                    "relationships_following": [
                        {"title": "alice"},
                        {"title": "bob"},
                    ]
                },
            )
            self._write_json(
                export,
                "your_instagram_activity/posts/posts_1.json",
                {"media": [{"title": "A post"}]},
            )
            self._write_json(
                export,
                "your_instagram_activity/comments/post_comments_1.json",
                {"comments": [{"string_map_data": {"Comment": {"value": "Nice"}}}]},
            )
            self._write_json(
                export,
                "your_instagram_activity/likes/liked_posts.json",
                {"likes_media_likes": [{"title": "liked post"}]},
            )
            self._write_json(
                export,
                "your_instagram_activity/shares/shared_posts.json",
                [{"title": "shared post"}],
            )

            report = build_audit(export)

        self.assertEqual(
            {name: len(group["records"]) for name, group in report["categories"].items()},
            {
                "posts": 1,
                "comments": 1,
                "likes": 1,
                "followers": 1,
                "following": 2,
                "shares": 1,
            },
        )
        self.assertEqual(
            report["relationships"]["mutual_followers_following"]["usernames"], ["alice"]
        )
        self.assertEqual(
            report["unavailable_data"]["profile_visitors"]["status"], "unavailable"
        )

    def test_reads_zip_without_extracting_and_marks_missing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = os.path.join(directory, "export.zip")
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr(
                    "export/your_instagram_activity/posts/posts_1.json",
                    json.dumps({"media": [{"title": "one"}]}),
                )

            report = build_audit(archive_path)
            self.assertEqual(report["categories"]["posts"]["status"], "available")
            self.assertEqual(report["categories"]["followers"]["status"], "not_in_export")
            self.assertIsNone(
                report["relationships"]["mutual_followers_following"]["count"]
            )
            self.assertFalse(os.path.exists(os.path.join(directory, "export")))


if __name__ == "__main__":
    unittest.main()
