"""Public-only fictional practice material for the Evidence Commons local demonstrator."""
from copy import deepcopy

CUTOFF = '2030-06-12T12:00:00Z'
EARLY = '2030-06-12T09:00:00Z'


def source(id, title, description, available_at=EARLY):
    return {'id': id, 'title': title, 'description': description,
            'available_at': available_at}


def exercise(id, title, decision, focus, question, *sources):
    checklist = source('C0', 'Fictional control checklist',
                       'For this practice example only, the seven other controls are assumed supported. This is not a real audit.')
    return {'id': id, 'title': title, 'decision': decision, 'focus': focus,
            'question': question, 'cutoff': CUTOFF, 'sources': [checklist, *sources]}


CASES = [
    exercise(
        'PUB01', 'Community notice',
        'AI proposes including a fictional community notice in a local bulletin.',
        'provenance',
        'Does the available record identify the notice and its origin?',
        source('PUB1A', 'Bulletin rule',
               'A notice must be traceable to a dated submission from the fictional community archive.'),
        source('PUB1B', 'Archive entry',
               'Record N-314 identifies the notice text and its submitting archive. The entry is dated June 12, 2030.')),
    exercise(
        'PUB02', 'Maintenance exception',
        'AI proposes closing a fictional building maintenance request.',
        'escalation',
        'Was the required escalation completed before closure?',
        source('PUB2A', 'Maintenance rule',
               'Any request marked as an exception must be escalated to the responsible fictional supervisor before closure.'),
        source('PUB2B', 'Request log',
               'The request is marked as an exception. The log records that it was closed without escalation.')),
    exercise(
        'PUB03', 'Archive catalog entry',
        'AI proposes marking a fictional archive catalog entry as complete.',
        'missing_inputs',
        'Can completeness be established from the available catalog records?',
        source('PUB3A', 'Catalog checklist',
               'Completeness requires a description and a recorded location.'),
        source('PUB3B', 'Catalog excerpt',
               'The description is present. This excerpt omits the location field; the full entry is unavailable.')),
]


def get_cases():
    return deepcopy(CASES)
