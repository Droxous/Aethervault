import unittest

import update


def entry(name, version="1.0.0.0", **more):
    return {"Name": name, "InternalName": name, "AssemblyVersion": version, "DalamudApiLevel": 15,
            "DownloadLinkInstall": "https://x/latest.zip", "DownloadLinkUpdate": "https://x/latest.zip", **more}


class UpdateTests(unittest.TestCase):
    def test_comments_are_no_sources(self):
        self.assertEqual(["A/B", "C/D"], update.sources("# text\nA/B # note\n\n C/D \n"))

    def test_all_plugins_are_listed(self):
        plugins, problems = update.collect(["A/One", "A/Two"], [], lambda x: [entry(x.split("/")[1])])
        self.assertEqual((["One", "Two"], []), ([x["Name"] for x in plugins], problems))

    def test_unreachable_plugin_keeps_its_entry(self):
        def fetch(name):
            if name == "A/One":
                raise OSError("offline")
            return [entry("Two", "2.0.0.0")]
        old = [entry("One", RepoUrl="https://github.com/a/one"), entry("Two", RepoUrl="https://github.com/A/Two")]
        plugins, problems = update.collect(["A/One", "A/Two"], old, fetch)
        self.assertEqual(["1.0.0.0", "2.0.0.0"], [x["AssemblyVersion"] for x in plugins])
        self.assertEqual(1, len(problems))

    def test_broken_entry_is_left_out(self):
        plugins, problems = update.collect(["A/One"], [], lambda x: [{"Name": "One"}])
        self.assertEqual(([], 1), (plugins, len(problems)))

    def test_same_plugin_is_listed_once(self):
        plugins, problems = update.collect(["A/One", "B/One"], [], lambda x: [entry("One")])
        self.assertEqual((1, 1), (len(plugins), len(problems)))

    def test_links_lead_to_the_listed_release(self):
        newest = "https://github.com/a/one/releases/latest/download/latest.zip"
        found = update.pin([entry("One", DownloadLinkTesting=newest)], "A/One", "v1.2")[0]
        self.assertEqual("https://github.com/A/One/releases/download/v1.2/latest.zip", found["DownloadLinkTesting"])
        self.assertEqual("https://x/latest.zip", found["DownloadLinkInstall"])

    def test_removed_plugin_leaves_the_list(self):
        plugins, _ = update.collect(["A/Two"], [entry("One", RepoUrl="https://github.com/A/One")], lambda x: [entry("Two")])
        self.assertEqual(["Two"], [x["Name"] for x in plugins])


if __name__ == "__main__":
    unittest.main()
