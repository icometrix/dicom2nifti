# -*- coding: utf-8 -*-
"""
dicom2nifti

@author: abrys
"""

import os
import shutil
import tempfile
import unittest
from contextlib import ExitStack
from unittest import mock

import dicom2nifti.convert_dir as convert_directory
import tests.test_data as test_data


class TestConversionDirectory(unittest.TestCase):

    def test_convert_directory(self):

        tmp_output_dir = tempfile.mkdtemp()
        try:
            convert_directory.convert_directory(test_data.GENERIC_ANATOMICAL, tmp_output_dir)
            assert os.path.isfile(os.path.join(tmp_output_dir, '4_dicom2nifti.nii.gz'))

        finally:
            shutil.rmtree(tmp_output_dir)

    def test_convert_directory_duplicate_series_names(self):
        class FakeHeader:
            def __init__(self, series_id, series_number, description=None):
                self.SeriesInstanceUID = series_id
                self.SeriesNumber = series_number
                if description is not None:
                    self.SeriesDescription = description

            def __contains__(self, name):
                return name in self.__dict__

        headers = [FakeHeader('1.2.3', 4, 'same'), FakeHeader('1.2.4', 4, 'same'), FakeHeader('1.2.5', '')]
        output_files = []

        def fake_convert(dicom_input, nifti_file, reorient):
            output_files.append(os.path.basename(nifti_file))

        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(convert_directory.os, 'walk', return_value=[('input', [], ['a.dcm', 'b.dcm', 'c.dcm'])]))
            stack.enter_context(mock.patch.object(convert_directory.common, 'is_dicom_file', return_value=True))
            stack.enter_context(mock.patch.object(convert_directory, 'dcmread', side_effect=headers))
            stack.enter_context(mock.patch.object(convert_directory, '_is_valid_imaging_dicom', return_value=True))
            stack.enter_context(mock.patch.object(convert_directory.convert_dicom, 'dicom_array_to_nifti', side_effect=fake_convert))
            with self.assertLogs(convert_directory.logger, level='WARNING') as logs:
                convert_directory.convert_directory('input', 'output')

        self.assertEqual(output_files, ['4_same.nii.gz', '4_same_2.nii.gz', '125.nii.gz'])
        self.assertTrue(any('Duplicate series name 4_same' in message for message in logs.output))

    def test_remove_accents(self):

        assert convert_directory._remove_accents(u'êén_ölîfānt@') == 'een_olifant'
        assert convert_directory._remove_accents(')(*&^%$#@!][{}\\"|,./?><') == ''


if __name__ == '__main__':
    unittest.main()
