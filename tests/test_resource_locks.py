import random
from unittest import TestCase

from runtime.resource_locks import ResourceOccupancy, conflicts, dependency_modules, module_resources, tag_resources


class ActiveTagTests(TestCase):
    def test_dependency_modules_preserve_all_claims_and_value_types(self):
        for value in (False, 0, 'off'):
            claims = tag_resources([dict(key='state.mode', mode='require', value=value)],
                                   setup=['a'], cleanup=['a'], runtime=['b'], observed=['c'],
                                   stable=['c'], protected=['d'], exclusive=True)
            restored = module_resources(dependency_modules(claims))
            self.assertEqual(restored, claims)
            self.assertIs(type(restored['required_states']['state.mode']), type(value))

    def test_random_add_remove_sequences_match_pairwise_reference(self):
        rng = random.Random(913)
        names = ['board', 'user_account', 'registration_enabled', 'project', 'notification']
        scopes = [tag_resources(observed=rng.choices(names, k=rng.randrange(3)),
                                protected=rng.choices(names, k=rng.randrange(3)),
                                stable=rng.choices(names, k=rng.randrange(2)),
                                runtime=rng.choices(names, k=rng.randrange(2)), exclusive=rng.randrange(8) == 0)
                  for _ in range(60)]
        index, active = ResourceOccupancy(), []
        for _ in range(60):
            if active and rng.randrange(2):
                index.remove(active.pop(rng.randrange(len(active))))
            else:
                scope = rng.choice(scopes)
                index.add(scope)
                active.append(scope)
            for candidate in scopes:
                self.assertEqual(index.conflicts(candidate), any(conflicts(scope, candidate) for scope in active))
        for scope in active:
            index.remove(scope)
        self.assertEqual(index.total, 0)
        self.assertFalse(index.by_tag)
        self.assertFalse(index.conflicts(tag_resources(exclusive=True)))
