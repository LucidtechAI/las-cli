import base64
import json
from threading import Event
from unittest.mock import Mock

import pytest
from tests import service, util


@pytest.mark.parametrize('metadata', [('--metadata', str(util.metadata_path())), ()])
def test_datasets_create(parser, client, metadata, name_and_description):
    args = [
        'datasets',
        'create',
        *metadata,
        *name_and_description,
    ]
    util.main_parser(parser, client, args)


@pytest.mark.parametrize('metadata', [('--metadata', str(util.metadata_path())), ()])
def test_datasets_update(parser, client, metadata, name_and_description):
    args = [
        'datasets',
        'update',
        service.create_dataset_id(),
        *metadata,
        *name_and_description,
    ]

    if len(args) == 3:  # patch call requires at least one change
        with pytest.raises(Exception):
            util.main_parser(parser, client, args)
    else:
        util.main_parser(parser, client, args)


def test_datasets_list(parser, client, list_defaults):
    args = [
        'datasets',
        'list',
        *list_defaults,
    ]
    util.main_parser(parser, client, args)


def test_datasets_get(parser, client):
    args = [
        'datasets',
        'get',
        service.create_dataset_id(),
    ]
    util.main_parser(parser, client, args)


@pytest.mark.skip
@pytest.mark.parametrize('delete_documents', [('--delete-documents',), ()])
def test_datasets_delete(parser, client, delete_documents):
    args = [
        'datasets',
        'delete',
        service.create_dataset_id(),
        *delete_documents,
    ]
    util.main_parser(parser, client, args)


@pytest.mark.parametrize('no_cache', [('--no-cache',), ()])
def test_datasets_create_documents(parser, client, create_documents_input, no_cache):
    args = [
        'datasets',
        'create-documents',
        service.create_dataset_id(),
        create_documents_input,
        *no_cache,
    ]
    util.main_parser(parser, client, args)


def test_datasets_get_documents(parser, tmp_path):
    started = Event()
    content = b'\xff\xd8\xff\xe0'

    def list_documents(dataset_id, next_token=None):
        if next_token is None:
            return {'documents': [{'documentId': 'cached'}, {'documentId': 'first'}], 'nextToken': 'page2'}
        assert next_token == 'page2'
        assert started.wait(5), 'The first download should start before listing the next page'
        return {'documents': [{'documentId': 'second'}, {'documentId': 'extra'}], 'nextToken': 'page3'}

    def get_document(document_id):
        if document_id == 'first':
            started.set()
        return {'documentId': document_id, 'content': base64.b64encode(content)}

    client = Mock()
    client.list_documents.side_effect = list_documents
    client.get_document.side_effect = get_document
    (tmp_path / 'cached.jpg').write_bytes(b'cached')
    args = [
        'datasets', 'get-documents', service.create_dataset_id(), str(tmp_path),
        '--max-results', '2', '--chunk-size', '3',
    ]
    result = util.main_parser(parser, client, args)

    assert result == {'Total downloaded documents': 3}
    assert client.get_document.call_count == 2
    assert (tmp_path / 'cached.jpg').read_bytes() == b'cached'
    for name in ('first', 'second'):
        assert (tmp_path / f'{name}.jpg').read_bytes() == content
        assert json.loads((tmp_path / f'{name}.json').read_text()) == []


@pytest.mark.parametrize('operations', [
    (json.dumps([{'type': 'remove-duplicates', 'options': {}}]),)
])
def test_datasets_create_transformation(parser, client, operations):
    args = [
        'datasets',
        'create-transformation',
        service.create_dataset_id(),
        *operations,
    ]
    util.main_parser(parser, client, args)


def test_datasets_list_transformations(parser, client, list_defaults):
    args = [
        'datasets',
        'list-transformations',
        service.create_dataset_id(),
        *list_defaults,
    ]
    util.main_parser(parser, client, args)


def test_datasets_delete_transformation(parser, client):
    args = [
        'datasets',
        'delete-transformation',
        service.create_dataset_id(),
        service.create_transformation_id(),
    ]
    util.main_parser(parser, client, args)
