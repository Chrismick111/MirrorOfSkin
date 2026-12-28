"""Local stock voice audition. FMOD is opened only inside the child, never in the game.
Only the built-in action table may select a bank or event. No decoded audio is saved.
"""
from pathlib import Path
import ctypes as c
import hashlib,json,os,re,sys,threading,time,subprocess

INDEX = {
 "banks": {
  "10SV-001": "Voice_Default_S8_1.bank",
  "10SV-001-01": "Voice_Default_S8_1.bank",
  "10SV-002_1": "Voice_Default_S8_1.bank",
  "10SV-002_1-03": "Voice_Default_S8_1.bank",
  "10SV-003_1": "Voice_Default_S8_1.bank",
  "10SV-003_2": "Voice_Default_S8_1.bank",
  "10SV-004": "Voice_Default_S8_1.bank",
  "10SV-005": "Voice_Default_S8_1.bank",
  "10SV-006": "Voice_Default_S8_1.bank",
  "10SV-007": "Voice_Default_S8_1.bank",
  "10SV-008_a": "Voice_Default_S8_1.bank",
  "10SV-009": "Voice_Default_S8_1.bank",
  "10SV-010": "Voice_Default_S8_1.bank",
  "10SV-011": "Voice_Default_S8_1.bank",
  "10SV-012": "Voice_Default_S8_2.bank",
  "10SV-012-02": "Voice_Default_S8_2.bank",
  "10SV-013": "Voice_Default_S8_2.bank",
  "10SV-013-02": "Voice_Default_S8_2.bank",
  "10SV-014": "Voice_Default_S8_2.bank",
  "10SV-015": "Voice_Default_S8_2.bank",
  "10SV-015-1": "Voice_Default_S8_2.bank",
  "10SV-015-2": "Voice_Default_S8_2.bank",
  "10SV-016-03": "Voice_Default_S8_2.bank",
  "10SV-017": "Voice_Default_S8_2.bank",
  "10SV-018": "Voice_Default_S8_2.bank",
  "10SV-019": "Voice_Default_S8_2.bank",
  "10SV-019-01": "Voice_Default_S8_2.bank",
  "10SV-019-02": "Voice_Default_S8_2.bank",
  "10SV-019-03": "Voice_Default_S8_2.bank",
  "10SV-019-04": "Voice_Default_S8_2.bank",
  "10SV-022-1-01": "Voice_Default_S8_1.bank",
  "10SV-022-1-03": "Voice_Default_S8_1.bank",
  "10SV-022-2-01": "Voice_Default_S8_1.bank",
  "10SV-022-2-02": "Voice_Default_S8_1.bank",
  "10SV-022-2-03": "Voice_Default_S8_1.bank",
  "10SV-022-2-04": "Voice_Default_S8_1.bank",
  "10SV-022-2-05": "Voice_Default_S8_1.bank",
  "10SV-022-2-06": "Voice_Default_S8_1.bank",
  "10SV-022-3-02": "Voice_Default_S8_1.bank",
  "10SV-024-01": "Voice_Default_S8_1.bank",
  "10SV-026": "Voice_Default_S8_1.bank",
  "10SV-027": "Voice_Default_S8_1.bank",
  "10SV-029": "Voice_Default_S8_1.bank",
  "10SV-031": "Voice_Default_S8_1.bank",
  "10SV-032": "Voice_Default_S8_1.bank",
  "10SV-034": "Voice_Default_S8_1.bank",
  "10SV-036-01": "Voice_Default_S8_1.bank",
  "10SV-038_a_1": "Voice_Default_S8_2.bank",
  "10SV-038_a_2": "Voice_Default_S8_2.bank",
  "10SV-038_b": "Voice_Default_S8_2.bank",
  "10SV-038_b-01": "Voice_Default_S8_2.bank",
  "10SV-039_1": "Voice_Default_S8_2.bank",
  "10SV-039_2": "Voice_Default_S8_2.bank",
  "10SV-040": "Voice_Default_S8_2.bank",
  "10SV-041": "Voice_Default_S8_2.bank",
  "10SV-044_a_1": "Voice_Default_S8_2.bank",
  "10SV-044_a_2": "Voice_Default_S8_2.bank",
  "10SV-044_a_3": "Voice_Default_S8_2.bank",
  "10SV-044_b_1": "Voice_Default_S8_2.bank",
  "10SV-044_b_2": "Voice_Default_S8_2.bank",
  "10SV-044_b_3": "Voice_Default_S8_2.bank",
  "10SV-046": "Voice_Default_S8_2.bank",
  "10SV-047": "Voice_Default_S8_2.bank",
  "10SV-048": "Voice_Default_S8_2.bank",
  "10SV-049": "Voice_Default_S8_2.bank",
  "10SV-050-01": "Voice_Default_S8_3.bank",
  "10SV-050-03": "Voice_Default_S8_3.bank",
  "10SV-051_1": "Voice_Default_S8_3.bank",
  "10SV-051_2": "Voice_Default_S8_3.bank",
  "10SV-052_1": "Voice_Default_S8_3.bank",
  "10SV-052_2": "Voice_Default_S8_3.bank",
  "10SV-053_2": "Voice_Default_S8_3.bank",
  "10SV-054": "Voice_Default_S8_3.bank",
  "10SV-056_1": "Voice_Default_S8_3.bank",
  "10SV-056_2": "Voice_Default_S8_3.bank",
  "10SV-056_3": "Voice_Default_S8_3.bank",
  "10SV-057_1": "Voice_Default_S8_3.bank",
  "10SV-057_2": "Voice_Default_S8_3.bank",
  "10SV-059": "Voice_Default_S8_3.bank",
  "10SV-066": "Voice_Default_S8_3.bank",
  "10SV-067": "Voice_Default_S8_3.bank",
  "10SV-067-01": "Voice_Default_S8_3.bank",
  "10SV-073": "Voice_Default_S8_3.bank",
  "10SV-076_a": "Voice_Default_S8_3.bank",
  "10SV-076_a-01": "Voice_Default_S8_3.bank",
  "10SV-076_a-02": "Voice_Default_S8_3.bank",
  "10SV-076_b": "Voice_Default_S8_3.bank",
  "10SV-076_b-01": "Voice_Default_S8_3.bank",
  "10SV-076_b-02": "Voice_Default_S8_3.bank",
  "10SV-078_a": "Voice_Default_S8_3.bank",
  "10SV-078_b": "Voice_Default_S8_3.bank",
  "10SV-078_c": "Voice_Default_S8_3.bank",
  "10SV-083": "Voice_Default_S8_3.bank",
  "10SV-084": "Voice_Default_S8_3.bank",
  "10SV-087": "Voice_Default_S8_3.bank",
  "10SV-087-01": "Voice_Default_S8_3.bank",
  "10SV-087-02": "Voice_Default_S8_3.bank",
  "10SV-088_a": "Voice_Default_S8_3.bank",
  "10SV-088_a-01": "Voice_Default_S8_3.bank",
  "10SV-088_a-02": "Voice_Default_S8_3.bank",
  "10SV-088_a-03": "Voice_Default_S8_3.bank",
  "10SV-088_b": "Voice_Default_S8_3.bank",
  "10SV-088_b-01": "Voice_Default_S8_3.bank",
  "10SV-088_b-06": "Voice_Default_S8_3.bank",
  "10SV-088_c": "Voice_Default_S8_3.bank",
  "10SV-088_c-01": "Voice_Default_S8_3.bank",
  "10SV-088_c-02": "Voice_Default_S8_3.bank",
  "10SV-088_c-03": "Voice_Default_S8_3.bank",
  "10SV-089": "Voice_Default_S8_3.bank",
  "10SV-090": "Voice_Default_S8_1.bank",
  "10SV-091": "Voice_Default_S8_1.bank",
  "10SV-092": "Voice_Default_S8_1.bank",
  "10SV-093": "Voice_Default_S8_1.bank",
  "10SV-095": "Voice_Default_S8_1.bank",
  "10SV-096": "Voice_Default_S8_1.bank",
  "10SV-097": "Voice_Default_S8_1.bank",
  "10SV-098": "Voice_Default_S8_1.bank",
  "10SV-099": "Voice_Default_S8_1.bank",
  "10SV-100": "Voice_Default_S8_1.bank",
  "10SV-100-01": "Voice_Default_S8_1.bank",
  "10SV-100-02": "Voice_Default_S8_1.bank",
  "10SV-101": "Voice_Default_S8_2.bank",
  "10SV-103": "Voice_Default_S8_2.bank",
  "10SV-104": "Voice_Default_S8_2.bank",
  "10SV-105": "Voice_Default_S8_2.bank",
  "10SV-106": "Voice_Default_S8_2.bank",
  "10SV-107": "Voice_Default_S8_2.bank",
  "10SV-108": "Voice_Default_S8_2.bank",
  "10SV-109": "Voice_Default_S8_2.bank",
  "10SV-110": "Voice_Default_S8_2.bank",
  "10SV-111": "Voice_Default_S8_2.bank",
  "10SV-112": "Voice_Default_S8_2.bank",
  "10SV-113": "Voice_Default_S8_2.bank",
  "10SV-114_A": "Voice_Default_S8_2.bank",
  "10SV-114_B": "Voice_Default_S8_2.bank",
  "10SV-115": "Voice_Default_S8_2.bank",
  "10SV-116": "Voice_Default_S8_2.bank",
  "10SV-117_A": "Voice_Default_S8_2.bank",
  "10SV-117_B": "Voice_Default_S8_2.bank",
  "10SV-118": "Voice_Default_S8_2.bank",
  "10SV-119": "Voice_Default_S8_3.bank",
  "10SV-120_A": "Voice_Default_S8_3.bank",
  "10SV-120_B": "Voice_Default_S8_3.bank",
  "10SV-121": "Voice_Default_S8_3.bank",
  "10SV-122": "Voice_Default_S8_3.bank",
  "10SV-123": "Voice_Default_S8_3.bank",
  "10SV-124": "Voice_Default_S8_3.bank",
  "10SV-126": "Voice_Default_S8_3.bank",
  "10SV-127": "Voice_Default_S8_3.bank",
  "10SV-128_A": "Voice_Default_S8_3.bank",
  "10SV-128_B": "Voice_Default_S8_3.bank",
  "10SV-128_C": "Voice_Default_S8_3.bank",
  "10SV-129_A": "Voice_Default_S8_3.bank",
  "10SV-130": "Voice_Default_S8_3.bank",
  "10SV-131": "Voice_Default_S8_3.bank",
  "10SV-132": "Voice_Default_S8_3.bank",
  "10SV-133": "Voice_Default_S8_3.bank",
  "10SV-134": "Voice_Default_S8_3.bank",
  "10SV-135": "Voice_Default_S8_3.bank",
  "10SV-136": "Voice_Default_S8_3.bank",
  "10SV-137_a": "Voice_Default_S8_3.bank",
  "10SV-137_b": "Voice_Default_S8_3.bank",
  "10SV-137_c": "Voice_Default_S8_3.bank",
  "10SV-138": "Voice_Default_S8_3.bank",
  "10SV-139": "Voice_Default_S8_3.bank",
  "10SV-140": "Voice_Default_S8_3.bank",
  "10SV-141": "Voice_Default_S8_3.bank",
  "10SV-142": "Voice_Default_S8_3.bank",
  "10SV-143_a": "Voice_Default_S8_3.bank",
  "10SV-143_b": "Voice_Default_S8_3.bank",
  "10SV-144": "Voice_Default_S8_3.bank",
  "10SV-145": "Voice_Default_S8_1.bank",
  "10SV-146": "Voice_Default_S8_1.bank",
  "10SV-147": "Voice_Default_S8_1.bank",
  "10SV-147-01": "Voice_Default_S8_1.bank",
  "10SV-148": "Voice_Default_S8_1.bank",
  "10SV-150-01": "Voice_Default_S8_2.bank",
  "10SV-150-02": "Voice_Default_S8_2.bank",
  "10SV-150-03": "Voice_Default_S8_2.bank",
  "10SV-150-04": "Voice_Default_S8_2.bank",
  "10SV-151-01": "Voice_Default_S8_2.bank",
  "10SV-151-02": "Voice_Default_S8_2.bank",
  "10SV-151-03": "Voice_Default_S8_2.bank",
  "10SV-151-04": "Voice_Default_S8_2.bank",
  "10SV-152_a-01": "Voice_Default_S8_2.bank",
  "10SV-152_a-02": "Voice_Default_S8_2.bank",
  "10SV-153_a-01": "Voice_Default_S8_2.bank",
  "10SV-153_b-02": "Voice_Default_S8_2.bank",
  "10SV-153_b-03": "Voice_Default_S8_2.bank",
  "10SV-153_b-04": "Voice_Default_S8_2.bank",
  "10SV-153_b-05": "Voice_Default_S8_2.bank",
  "10SV-154": "Voice_Default_S8_2.bank",
  "10SV-155": "Voice_Default_S8_2.bank",
  "10SV-156_2_1-01": "Voice_Default_S8_2.bank",
  "10SV-156_2_1-05": "Voice_Default_S8_2.bank",
  "10SV-156_2_2-01": "Voice_Default_S8_2.bank",
  "10SV-156_2_2-04": "Voice_Default_S8_2.bank",
  "10SV-156_2_2-05": "Voice_Default_S8_2.bank",
  "10SV-156_2_3-02": "Voice_Default_S8_2.bank",
  "10SV-156_2_3-04": "Voice_Default_S8_2.bank",
  "10SV-156_2_3-05": "Voice_Default_S8_2.bank",
  "10SV-157": "Voice_Default_S8_1.bank",
  "10SV-158": "Voice_Default_S8_1.bank",
  "10SV-159": "Voice_Default_S8_1.bank",
  "10SV-160": "Voice_Default_S8_1.bank",
  "10SV-161": "Voice_Default_S8_1.bank",
  "10SV-162": "Voice_Default_S8_1.bank",
  "10SV-163": "Voice_Default_S8_1.bank",
  "10SV-164": "Voice_Default_S8_1.bank",
  "10SV-165": "Voice_Default_S8_1.bank",
  "10SV-166": "Voice_Default_S8_1.bank",
  "5SV-001": "Voice_Default_S5_3.bank",
  "5SV-004-03_01": "Voice_Default_S5_3.bank",
  "5SV-004-03_01-01": "Voice_Default_S5_3.bank",
  "5SV-004-03_02-01": "Voice_Default_S5_3.bank",
  "5SV-004-03_02-02": "Voice_Default_S5_3.bank",
  "5SV-004-03_02-03": "Voice_Default_S5_3.bank",
  "5SV-004-03_03-03": "Voice_Default_S5_3.bank",
  "5SV-004-03_04": "Voice_Default_S5_3.bank",
  "5SV-006": "Voice_Default_S5_4.bank",
  "5SV-007": "Voice_Default_S5_4.bank",
  "5SV-008": "Voice_Default_S5_4.bank",
  "5SV-009": "Voice_Default_S5_4.bank",
  "5SV-010": "Voice_Default_S5_4.bank",
  "5SV-011-01_02": "Voice_Default_S5_4.bank",
  "5SV-011-01_03": "Voice_Default_S5_4.bank",
  "5SV-011-02_01": "Voice_Default_S5_4.bank",
  "5SV-011-02_03": "Voice_Default_S5_4.bank",
  "5SV-011-02_04": "Voice_Default_S5_4.bank",
  "5SV-011_01": "Voice_Default_S5_4.bank",
  "6SV-001_3-01": "Voice_Default_S6_4.bank",
  "6SV-001_3-02": "Voice_Default_S6_4.bank",
  "6SV-002_1-01": "Voice_Default_S6_4.bank",
  "6SV-002_2": "Voice_Default_S6_4.bank",
  "6SV-002_3": "Voice_Default_S6_4.bank",
  "6SV-002_4-01": "Voice_Default_S6_4.bank",
  "6SV-002_4-02": "Voice_Default_S6_4.bank",
  "6SV-007": "Voice_Default_S6_4.bank",
  "6SV-010-001": "Voice_Default_S6_4.bank",
  "6SV-010-002": "Voice_Default_S6_4.bank",
  "6SV-010-003-01": "Voice_Default_S6_4.bank",
  "6SV-013-001": "Voice_Default_S6_4.bank",
  "6SV-013-002": "Voice_Default_S6_4.bank",
  "6SV-017_1": "Voice_Default_S6_4.bank",
  "6SV-017_1-02": "Voice_Default_S6_4.bank",
  "6SV-017_1-04": "Voice_Default_S6_4.bank",
  "6SV-017_1-05": "Voice_Default_S6_4.bank",
  "6SV-017_1-06": "Voice_Default_S6_4.bank",
  "6SV-017_1-07": "Voice_Default_S6_4.bank",
  "6SV-017_1-08": "Voice_Default_S6_4.bank",
  "6SV-017_2": "Voice_Default_S6_4.bank",
  "6SV-017_2-02": "Voice_Default_S6_4.bank",
  "6SV-018-04": "Voice_Default_S6_3.bank",
  "6SV-019-001-01": "Voice_Default_S6_3.bank",
  "6SV-019-002-01": "Voice_Default_S6_3.bank",
  "6SV-019-002-02": "Voice_Default_S6_3.bank",
  "6SV-019-003": "Voice_Default_S6_3.bank",
  "6SV-019-004": "Voice_Default_S6_3.bank",
  "6SV-020-001": "Voice_Default_S6_3.bank",
  "6SV-023": "Voice_Default_S6_3.bank",
  "6SV-024": "Voice_Default_S6_3.bank",
  "6SV-025": "Voice_Default_S6_3.bank",
  "6SV-026": "Voice_Default_S6_3.bank",
  "6SV-BR-A-001": "Voice_Default_S6_4.bank",
  "6SV-BR-A-001-02": "Voice_Default_S6_4.bank",
  "6SV-BR-A-001-03": "Voice_Default_S6_4.bank",
  "6SV-BR-A-001-04": "Voice_Default_S6_4.bank",
  "6SV-BR-A-002": "Voice_Default_S6_4.bank",
  "6SV-BR-A-002-01": "Voice_Default_S6_4.bank",
  "6SV-BR-A-002-02": "Voice_Default_S6_4.bank",
  "6SV-BR-A-002-03": "Voice_Default_S6_4.bank",
  "6SV-BR-A-002-04": "Voice_Default_S6_4.bank",
  "7SV-030-01": "Voice_Default_S5_1.bank",
  "7SV-031": "Voice_Default_S5_1.bank",
  "7SV-032": "Voice_Default_S5_1.bank",
  "7SV-033": "Voice_Default_S5_1.bank",
  "7SV-034": "Voice_Default_S5_1.bank",
  "7SV-035": "Voice_Default_S5_1.bank",
  "7SV-036": "Voice_Default_S5_1.bank",
  "7SV-037-01": "Voice_Default_S5_1.bank",
  "7SV-037-01-01": "Voice_Default_S5_1.bank",
  "7SV-037-01-02": "Voice_Default_S5_1.bank",
  "7SV-037-01-03": "Voice_Default_S5_1.bank",
  "7SV-037-02": "Voice_Default_S5_1.bank",
  "7SV-037-02-01": "Voice_Default_S5_1.bank",
  "7SV-037-02-03": "Voice_Default_S5_1.bank",
  "7SV-037-03": "Voice_Default_S5_1.bank",
  "7SV-037-03-01": "Voice_Default_S5_1.bank",
  "7SV-037-03-02": "Voice_Default_S5_1.bank",
  "7SV-037-04-01": "Voice_Default_S5_1.bank",
  "7SV-037-04-02": "Voice_Default_S5_1.bank",
  "7SV-037-05": "Voice_Default_S5_1.bank",
  "7SV-040": "Voice_Default_S5_2.bank",
  "7SV-041": "Voice_Default_S5_2.bank",
  "7SV-042": "Voice_Default_S5_2.bank",
  "7SV-043": "Voice_Default_S5_2.bank",
  "7SV-044": "Voice_Default_S5_2.bank",
  "7SV-045": "Voice_Default_S5_2.bank",
  "7SV-046": "Voice_Default_S5_2.bank",
  "7SV-047-01-02": "Voice_Default_S5_2.bank",
  "7SV-047-01-03": "Voice_Default_S5_2.bank",
  "7SV-047-02": "Voice_Default_S5_2.bank",
  "7SV-047-03": "Voice_Default_S5_2.bank",
  "7SV-047-03-01": "Voice_Default_S5_2.bank",
  "7SV-047-03-03": "Voice_Default_S5_2.bank",
  "7SV-048": "Voice_Default_S5_2.bank",
  "7SV-048-01": "Voice_Default_S5_2.bank",
  "7SV-048-02": "Voice_Default_S5_2.bank",
  "7SV-048-03": "Voice_Default_S5_2.bank",
  "7SV-050-01": "Voice_Default_S5_3.bank",
  "7SV-050-02": "Voice_Default_S5_3.bank",
  "7SV-050-03": "Voice_Default_S5_3.bank",
  "7SV-050-05": "Voice_Default_S5_3.bank",
  "7SV-051-01": "Voice_Default_S5_3.bank",
  "7SV-051-02-01": "Voice_Default_S5_3.bank",
  "7SV-051-03-03": "Voice_Default_S5_3.bank",
  "7SV-053-01": "Voice_Default_S5_3.bank",
  "7SV-053-03": "Voice_Default_S5_3.bank",
  "7SV-053-04": "Voice_Default_S5_3.bank",
  "7SV-053-06-03": "Voice_Default_S5_3.bank",
  "7SV-054-01-01": "Voice_Default_S5_3.bank",
  "7SV-054-01-03": "Voice_Default_S5_3.bank",
  "7SV-054-02": "Voice_Default_S5_3.bank",
  "7SV-054-02-02": "Voice_Default_S5_3.bank",
  "7SV-054-03": "Voice_Default_S5_3.bank",
  "7SV-054-03-02": "Voice_Default_S5_3.bank",
  "7SV-054-04-01": "Voice_Default_S5_3.bank",
  "7SV-055-01-01": "Voice_Default_S5_3.bank",
  "7SV-055-01-02": "Voice_Default_S5_3.bank",
  "7SV-055-03": "Voice_Default_S5_3.bank",
  "7SV-055-03-02": "Voice_Default_S5_3.bank",
  "7SV-055-03-03": "Voice_Default_S5_3.bank",
  "7SV-056": "Voice_Default_S5_3.bank",
  "7SV-057": "Voice_Default_S5_3.bank",
  "7SV-058": "Voice_Default_S5_3.bank",
  "7SV-059": "Voice_Default_S5_3.bank",
  "7SV-060": "Voice_Default_S5_3.bank",
  "7SV-065": "Voice_Default_S5_3.bank",
  "7SV-066": "Voice_Default_S5_3.bank",
  "7SV-068": "Voice_Default_S5_3.bank",
  "7SV-068-01": "Voice_Default_S5_3.bank",
  "7SV-068-02": "Voice_Default_S5_3.bank",
  "7SV-068-06": "Voice_Default_S5_3.bank",
  "7SV-068-07": "Voice_Default_S5_3.bank",
  "7SV-072": "Voice_Default_S5_3.bank",
  "7SV-072-01": "Voice_Default_S5_3.bank",
  "7SV-072-02": "Voice_Default_S5_3.bank",
  "7SV-072-03": "Voice_Default_S5_3.bank",
  "7SV-072-04": "Voice_Default_S5_3.bank",
  "7SV-072-05": "Voice_Default_S5_3.bank",
  "7SV-072-07": "Voice_Default_S5_3.bank",
  "7SV-086": "Voice_Default_S5_3.bank",
  "7SV-087": "Voice_Default_S5_3.bank",
  "7SV-088": "Voice_Default_S5_3.bank",
  "7SV-094": "Voice_Default_S5_3.bank",
  "7SV-098": "Voice_Default_S5_3.bank",
  "7SV-099": "Voice_Default_S5_3.bank",
  "7SV-100": "Voice_Default_S5_3.bank",
  "7SV-101": "Voice_Default_S5_3.bank",
  "7SV-BV-005": "Voice_Default_S7_3.bank",
  "7SV-BV-006": "Voice_Default_S7_3.bank",
  "7SV-BV-007": "Voice_Default_S7_3.bank",
  "7SV-BV-008": "Voice_Default_S7_3.bank",
  "7SV-BV-009": "Voice_Default_S7_3.bank",
  "7SV-BV-010": "Voice_Default_S7_3.bank",
  "7SV-BV-011": "Voice_Default_S7_3.bank",
  "7SV-BV-012": "Voice_Default_S7_3.bank",
  "7SV-BV-013-1_1": "Voice_Default_S7_3.bank",
  "7SV-BV-013-1_1-01": "Voice_Default_S7_3.bank",
  "7SV-BV-013-3-02": "Voice_Default_S7_3.bank",
  "7SV-BV-014-1_3": "Voice_Default_S7_3.bank",
  "7SV-BV-014-1_4": "Voice_Default_S7_3.bank",
  "7SV-BV-014-1_5": "Voice_Default_S7_3.bank",
  "7SV-BV-016": "Voice_Default_S7_3.bank",
  "7SV-BV-017": "Voice_Default_S7_3.bank",
  "7SV-BV-018-1_2-02": "Voice_Default_S7_3.bank",
  "7SV-BV-018-1_3": "Voice_Default_S7_3.bank",
  "7SV-BV-019-1_1-01": "Voice_Default_S7_3.bank",
  "7SV-BV-019-1_2": "Voice_Default_S7_3.bank",
  "7SV-BV-019-1_3": "Voice_Default_S7_3.bank",
  "7SV-BV-020-1_2": "Voice_Default_S7_3.bank",
  "7SV-BV-020-1_3": "Voice_Default_S7_3.bank",
  "7SV-BV-021_1": "Voice_Default_S7_3.bank",
  "7SV-BV-021_2": "Voice_Default_S7_3.bank",
  "7SV-BV-023-1": "Voice_Default_S7_4.bank",
  "7SV-BV-024-1": "Voice_Default_S7_4.bank",
  "7SV-BV-024-2": "Voice_Default_S7_4.bank",
  "7SV-BV-024-3": "Voice_Default_S7_4.bank",
  "7SV-BV-027-1": "Voice_Default_S7_4.bank",
  "7SV-BV-027-2_1-01": "Voice_Default_S7_4.bank",
  "7SV-BV-027-2_2-02": "Voice_Default_S7_4.bank",
  "7SV-BV-027-3_1-02": "Voice_Default_S7_4.bank",
  "7SV-BV-027-3_1-03": "Voice_Default_S7_4.bank",
  "7SV-BV-027-3_2-03": "Voice_Default_S7_4.bank",
  "7SV-BV-027-3_2-05": "Voice_Default_S7_4.bank",
  "7SV-BV-027-3_3-01": "Voice_Default_S7_4.bank",
  "7SV-BV-028_3": "Voice_Default_S7_4.bank",
  "7SV-BV-029_1": "Voice_Default_S7_4.bank",
  "7SV-BV-029_2": "Voice_Default_S7_4.bank",
  "7SV-BV-029_3": "Voice_Default_S7_4.bank",
  "7SV-BV-031-01": "Voice_Default_S7_4.bank",
  "7SV-BV-032": "Voice_Default_S7_4.bank",
  "7SV-BV-032-01": "Voice_Default_S7_4.bank",
  "7SV-BV-033": "Voice_Default_S7_4.bank",
  "7SV-BV-034-01": "Voice_Default_S7_4.bank",
  "7SV-BV-034-02": "Voice_Default_S7_4.bank",
  "7SV-BV-035-01": "Voice_Default_S7_4.bank",
  "7SV-BV-035-02": "Voice_Default_S7_4.bank",
  "7SV-BV-036-01": "Voice_Default_S7_4.bank",
  "7SV-BV-036-02": "Voice_Default_S7_4.bank",
  "85SV-013_1_1-02": "Voice_Default_S8_3.bank",
  "85SV-013_1_1-03": "Voice_Default_S8_3.bank",
  "85SV-013_1_1-04": "Voice_Default_S8_3.bank",
  "85SV-013_1_2-01": "Voice_Default_S8_3.bank",
  "85SV-013_1_2-02": "Voice_Default_S8_3.bank",
  "85SV-013_1_2-03": "Voice_Default_S8_3.bank",
  "85SV-013_1_2-04": "Voice_Default_S8_3.bank",
  "85SV-013_2_1-02": "Voice_Default_S8_3.bank",
  "85SV-013_2_1-03": "Voice_Default_S8_3.bank",
  "85SV-013_2_2-02": "Voice_Default_S8_3.bank",
  "85SV-013_2_2-03": "Voice_Default_S8_3.bank",
  "85SV-013_2_3": "Voice_Default_S8_3.bank",
  "85SV-013_2_3-02": "Voice_Default_S8_3.bank",
  "85SV-013_2_3-03": "Voice_Default_S8_3.bank",
  "85SV-013_2_4": "Voice_Default_S8_3.bank",
  "85SV-013_3_1-01": "Voice_Default_S8_3.bank",
  "85SV-013_3_2-01": "Voice_Default_S8_3.bank",
  "85SV-013_3_3": "Voice_Default_S8_3.bank",
  "85SV-014": "Voice_Default_S8_3.bank",
  "85SV-015": "Voice_Default_S8_3.bank",
  "85SV-022_1": "Voice_Default_S8_3.bank",
  "85SV-022_1-01": "Voice_Default_S8_3.bank",
  "85SV-022_1-02": "Voice_Default_S8_3.bank",
  "85SV-022_1_1-01": "Voice_Default_S8_3.bank",
  "85SV-022_1_1-02": "Voice_Default_S8_3.bank",
  "85SV-022_1_2": "Voice_Default_S8_3.bank",
  "85SV-022_1_2-01": "Voice_Default_S8_3.bank",
  "85SV-022_1_2-02": "Voice_Default_S8_3.bank",
  "85SV-022_2-01": "Voice_Default_S8_3.bank",
  "85SV-023": "Voice_Default_S8_3.bank",
  "85SV-024_1-03": "Voice_Default_S8_3.bank",
  "85SV-024_2": "Voice_Default_S8_3.bank",
  "85SV-024_3": "Voice_Default_S8_3.bank",
  "85SV-030_1_1": "Voice_Default_S8_3.bank",
  "85SV-030_1_1-01": "Voice_Default_S8_3.bank",
  "85SV-030_1_2": "Voice_Default_S8_3.bank",
  "85SV-030_1_2-01": "Voice_Default_S8_3.bank",
  "85SV-030_1_3-01": "Voice_Default_S8_3.bank",
  "85SV-030_2_1": "Voice_Default_S8_3.bank",
  "85SV-030_2_1-01": "Voice_Default_S8_3.bank",
  "85SV-030_2_2": "Voice_Default_S8_3.bank",
  "85SV-030_2_2-01": "Voice_Default_S8_3.bank",
  "85SV-031": "Voice_Default_S8_3.bank",
  "85SV-036": "Voice_Default_S8_3.bank",
  "85SV-041": "Voice_Default_S8_3.bank",
  "85SV-045_1_1": "Voice_Default_S8_3.bank",
  "85SV-045_1_1-02": "Voice_Default_S8_3.bank",
  "85SV-045_1_2": "Voice_Default_S8_3.bank",
  "85SV-045_2_1": "Voice_Default_S8_3.bank",
  "85SV-045_2_1-01": "Voice_Default_S8_3.bank",
  "85SV-045_2_2-01": "Voice_Default_S8_3.bank",
  "85SV-045_2_3-01": "Voice_Default_S8_3.bank",
  "85SV-046_5": "Voice_Default_S8_3.bank",
  "85SV-046_5-01": "Voice_Default_S8_3.bank",
  "85SV-046_6": "Voice_Default_S8_3.bank",
  "85SV-048_3-01": "Voice_Default_S8_3.bank",
  "85SV-048_6": "Voice_Default_S8_3.bank",
  "85SV-054_1_1": "Voice_Default_S8_3.bank",
  "85SV-054_1_1-01": "Voice_Default_S8_3.bank",
  "85SV-054_1_1-02": "Voice_Default_S8_3.bank",
  "85SV-054_1_2": "Voice_Default_S8_3.bank",
  "85SV-054_1_2-01": "Voice_Default_S8_3.bank",
  "85SV-054_1_2-02": "Voice_Default_S8_3.bank",
  "85SV-054_2_1": "Voice_Default_S8_3.bank",
  "85SV-054_2_1-01": "Voice_Default_S8_3.bank",
  "85SV-054_2_1-02": "Voice_Default_S8_3.bank",
  "85SV-054_2_2": "Voice_Default_S8_3.bank",
  "85SV-054_2_2-01": "Voice_Default_S8_3.bank",
  "85SV-054_2_2-02": "Voice_Default_S8_3.bank",
  "85SV-054_2_3": "Voice_Default_S8_3.bank",
  "85SV-054_2_3-01": "Voice_Default_S8_3.bank",
  "85SV-054_2_3-02": "Voice_Default_S8_3.bank",
  "85SV-054_2_4": "Voice_Default_S8_3.bank",
  "85SV-054_2_4-01": "Voice_Default_S8_3.bank",
  "85SV-054_2_4-02": "Voice_Default_S8_3.bank",
  "85SV-055": "Voice_Default_S8_3.bank",
  "85SV-056": "Voice_Default_S8_3.bank",
  "85SV-063_1_1-01": "Voice_Default_S8_3.bank",
  "85SV-063_1_1-02": "Voice_Default_S8_3.bank",
  "85SV-063_1_2": "Voice_Default_S8_3.bank",
  "85SV-063_1_2-01": "Voice_Default_S8_3.bank",
  "85SV-063_1_2-02": "Voice_Default_S8_3.bank",
  "85SV-063_2_1": "Voice_Default_S8_3.bank",
  "85SV-063_2_1-01": "Voice_Default_S8_3.bank",
  "85SV-063_2_1-02": "Voice_Default_S8_3.bank",
  "85SV-063_2_2": "Voice_Default_S8_3.bank",
  "85SV-063_2_2-01": "Voice_Default_S8_3.bank",
  "85SV-063_2_2-02": "Voice_Default_S8_3.bank",
  "85SV-063_2_3-02": "Voice_Default_S8_3.bank",
  "85SV-064": "Voice_Default_S8_3.bank",
  "85SV-065_2": "Voice_Default_S8_3.bank",
  "85SV-066": "Voice_Default_S8_3.bank",
  "85SV-077_1_1": "Voice_Default_S8_4.bank",
  "85SV-077_1_1-01": "Voice_Default_S8_4.bank",
  "85SV-077_1_1-02": "Voice_Default_S8_4.bank",
  "85SV-077_1_2": "Voice_Default_S8_4.bank",
  "85SV-077_2_2-01": "Voice_Default_S8_4.bank",
  "85SV-077_2_3": "Voice_Default_S8_4.bank",
  "85SV-077_2_4": "Voice_Default_S8_4.bank",
  "85SV-077_2_5": "Voice_Default_S8_4.bank",
  "85SV-077_3": "Voice_Default_S8_4.bank",
  "85SV-077_3-01": "Voice_Default_S8_4.bank",
  "85SV-077_3-02": "Voice_Default_S8_4.bank",
  "85SV-078": "Voice_Default_S8_4.bank",
  "85SV-079": "Voice_Default_S8_4.bank",
  "85SV-080": "Voice_Default_S8_4.bank",
  "85SV-081": "Voice_Default_S8_4.bank",
  "85SV-082": "Voice_Default_S8_4.bank",
  "85SV-090_1_1": "Voice_Default_S8_4.bank",
  "85SV-090_1_1-03": "Voice_Default_S8_4.bank",
  "85SV-090_1_2": "Voice_Default_S8_4.bank",
  "85SV-090_2_1": "Voice_Default_S8_4.bank",
  "85SV-090_2_1-03": "Voice_Default_S8_4.bank",
  "85SV-090_2_2": "Voice_Default_S8_4.bank",
  "85SV-090_2_2-03": "Voice_Default_S8_4.bank",
  "85SV-090_3_1": "Voice_Default_S8_4.bank",
  "85SV-090_3_2": "Voice_Default_S8_4.bank",
  "85SV-090_3_3": "Voice_Default_S8_4.bank",
  "85SV-090_3_4": "Voice_Default_S8_4.bank",
  "85SV-090_7_1": "Voice_Default_S8_4.bank",
  "85SV-091": "Voice_Default_S8_4.bank",
  "85SV-093_1": "Voice_Default_S8_4.bank",
  "85SV-093_2": "Voice_Default_S8_4.bank",
  "85SV-093_3": "Voice_Default_S8_4.bank",
  "85SV-093_4": "Voice_Default_S8_4.bank",
  "85SV-094_1": "Voice_Default_S8_4.bank",
  "85SV-094_2": "Voice_Default_S8_4.bank",
  "85SV-094_3": "Voice_Default_S8_4.bank",
  "85SV-094_4": "Voice_Default_S8_4.bank",
  "8SV-020": "Voice_Default_S6_2.bank",
  "8SV-023": "Voice_Default_S6_2.bank",
  "8SV-024": "Voice_Default_S6_2.bank",
  "8SV-027": "Voice_Default_S6_3.bank",
  "8SV-031": "Voice_Default_S6_3.bank",
  "8SV-034": "Voice_Default_S6_3.bank",
  "8SV-035": "Voice_Default_S6_3.bank",
  "8SV-036": "Voice_Default_S6_3.bank",
  "8SV-037": "Voice_Default_S6_3.bank",
  "8SV-038": "Voice_Default_S6_3.bank",
  "8SV-039": "Voice_Default_S6_3.bank",
  "8SV-040": "Voice_Default_S6_3.bank",
  "8SV-041": "Voice_Default_S6_3.bank",
  "8SV-042": "Voice_Default_S6_3.bank",
  "8SV-051": "Voice_Default_S6_3.bank",
  "8SV-052": "Voice_Default_S6_3.bank",
  "8SV-053": "Voice_Default_S6_3.bank",
  "8SV-054": "Voice_Default_S6_3.bank",
  "8SV-056": "Voice_Default_S6_3.bank",
  "8SV-057": "Voice_Default_S6_3.bank",
  "8SV-058": "Voice_Default_S6_3.bank",
  "8SV-059": "Voice_Default_S6_3.bank",
  "8SV-060": "Voice_Default_S6_3.bank",
  "8SV-061": "Voice_Default_S6_3.bank",
  "8SV-BR-A-001": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-02": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-04": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-08": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-09": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-10": "Voice_Default_S6_2.bank",
  "8SV-BR-A-001-12": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-04": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-06": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-07": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-08": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-10": "Voice_Default_S6_2.bank",
  "8SV-BR-A-002-11": "Voice_Default_S6_2.bank",
  "8SV-BR-B-001-01": "Voice_Default_S6_3.bank",
  "8SV-BR-B-002": "Voice_Default_S6_3.bank",
  "8SV-BR-B-002-01": "Voice_Default_S6_3.bank",
  "8SV-BR-B-002-03": "Voice_Default_S6_3.bank",
  "8SV-BR-B-003": "Voice_Default_S6_3.bank",
  "8SV-BR-B-003-01": "Voice_Default_S6_3.bank",
  "8SV-BR-C-001": "Voice_Default_S6_3.bank",
  "8SV-BR-C-001-01": "Voice_Default_S6_3.bank",
  "8SV-BR-C-001-02": "Voice_Default_S6_3.bank",
  "8SV-BR-C-002-01": "Voice_Default_S6_3.bank",
  "8SV-BR-C-002-02": "Voice_Default_S6_3.bank",
  "8SV-BR-C-003": "Voice_Default_S6_3.bank",
  "8SV-BR-C-003-01": "Voice_Default_S6_3.bank",
  "8SV-BR-D-001": "Voice_Default_S6_3.bank",
  "8SV-BR-D-001-01": "Voice_Default_S6_3.bank",
  "8SV-BR-D-002": "Voice_Default_S6_3.bank",
  "8SV-BR-D-002-01": "Voice_Default_S6_3.bank",
  "8SV-BR-D-003": "Voice_Default_S6_3.bank",
  "8SV-BR-D-003-01": "Voice_Default_S6_3.bank",
  "8SV-BR-E-001": "Voice_Default_S6_3.bank",
  "8SV-BR-E-001-01": "Voice_Default_S6_3.bank",
  "8SV-BR-E-002-01": "Voice_Default_S6_3.bank",
  "8SV-BR-E-002-02": "Voice_Default_S6_3.bank",
  "8SV-BR-E-002-04": "Voice_Default_S6_3.bank",
  "8SV-BR-E-002-05": "Voice_Default_S6_3.bank",
  "8SV-BR-E-003-05": "Voice_Default_S6_3.bank",
  "8SV-BR-F-001": "Voice_Default_S6_2.bank",
  "8SV-BR-F-001-01": "Voice_Default_S6_2.bank",
  "8SV-BR-F-001-02": "Voice_Default_S6_2.bank",
  "8SV-BR-F-001-03": "Voice_Default_S6_2.bank",
  "8SV-BR-G-001": "Voice_Default_S6_3.bank",
  "8SV-BR-G-002": "Voice_Default_S6_3.bank",
  "8SV-BR-G-003": "Voice_Default_S6_3.bank",
  "8SV-BR-G-004": "Voice_Default_S6_3.bank",
  "8SV-BR-G-005": "Voice_Default_S6_3.bank",
  "8SV-BR-G-007": "Voice_Default_S6_3.bank",
  "8SV-BR-G-008": "Voice_Default_S6_3.bank",
  "8SV-BR-G-009": "Voice_Default_S6_3.bank",
  "8SV-BR-G-010": "Voice_Default_S6_3.bank",
  "8SV-BR-G-011": "Voice_Default_S6_3.bank",
  "8SV-BR-G-012": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-001": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-002": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-003": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-004": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-005": "Voice_Default_S6_3.bank",
  "8SV-BR-GA-006": "Voice_Default_S6_3.bank",
  "952SV-001": "Voice_Default_S7_4.bank",
  "952SV-002": "Voice_Default_S7_4.bank",
  "952SV-004": "Voice_Default_S7_4.bank",
  "952SV-005": "Voice_Default_S7_4.bank",
  "952SV-006": "Voice_Default_S7_4.bank",
  "952SV-007": "Voice_Default_S7_4.bank",
  "952SV-101": "Voice_Default_S7_4.bank",
  "952SV-102": "Voice_Default_S7_4.bank",
  "952SV-105": "Voice_Default_S7_4.bank",
  "9SV-051-03": "Voice_Default_S7_4.bank",
  "9SV-051-03-1": "Voice_Default_S7_4.bank",
  "9SV-051-03-2": "Voice_Default_S7_4.bank",
  "9SV-051-04": "Voice_Default_S7_4.bank",
  "9SV-051-05": "Voice_Default_S7_4.bank",
  "9SV-051-06": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-1": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-1-03": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-2": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-2-04": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-2-05": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-3": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-3-01": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-3-04": "Voice_Default_S7_4.bank",
  "9SV-051-BR1-3-05": "Voice_Default_S7_4.bank",
  "9SV-051-BR2-1": "Voice_Default_S7_4.bank",
  "9SV-051-BR2-1-02": "Voice_Default_S7_4.bank",
  "9SV-051-BR2-2-01": "Voice_Default_S7_4.bank",
  "9SV-051-BR2-3": "Voice_Default_S7_4.bank",
  "9SV-BAT1-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-02": "Voice_Default_S7_2.bank",
  "9SV-BAT1-03_1": "Voice_Default_S7_2.bank",
  "9SV-BAT1-03_1-03": "Voice_Default_S7_2.bank",
  "9SV-BAT1-03_2-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-03_2-04": "Voice_Default_S7_2.bank",
  "9SV-BAT1-04_1-02": "Voice_Default_S7_2.bank",
  "9SV-BAT1-04_2": "Voice_Default_S7_2.bank",
  "9SV-BAT1-05_3-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-05_3-03": "Voice_Default_S7_2.bank",
  "9SV-BAT1-06_1-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-06_2-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-12": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR3-1": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR3-2": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR3-3": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR3-5": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-2": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-2-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-3": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-3-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-4": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-5-01": "Voice_Default_S7_2.bank",
  "9SV-BAT1-BR4-6": "Voice_Default_S7_2.bank",
  "9SV-BAT10-04-1": "Voice_Default_S7_3.bank",
  "9SV-BAT10-04-2": "Voice_Default_S7_3.bank",
  "9SV-BAT10-04-3": "Voice_Default_S7_3.bank",
  "9SV-BAT10-05-1": "Voice_Default_S7_3.bank",
  "9SV-BAT10-05-2": "Voice_Default_S7_3.bank",
  "9SV-BAT10-06": "Voice_Default_S7_3.bank",
  "9SV-BAT10-07": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR11-1": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR11-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR11-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR11-1-03": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR2-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR2-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR2-2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR4-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR4-2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR4-3-04": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR5-1": "Voice_Default_S7_3.bank",
  "9SV-BAT10-BR9-2": "Voice_Default_S7_3.bank",
  "9SV-BAT11-03": "Voice_Default_S7_3.bank",
  "9SV-BAT11-04-1": "Voice_Default_S7_3.bank",
  "9SV-BAT11-04-2": "Voice_Default_S7_3.bank",
  "9SV-BAT11-05": "Voice_Default_S7_3.bank",
  "9SV-BAT11-BR1": "Voice_Default_S7_3.bank",
  "9SV-BAT11-BR1-04": "Voice_Default_S7_3.bank",
  "9SV-BAT11-BR1-07": "Voice_Default_S7_3.bank",
  "9SV-BAT11-BR1-08": "Voice_Default_S7_3.bank",
  "9SV-BAT12-04-1": "Voice_Default_S7_3.bank",
  "9SV-BAT12-04-2": "Voice_Default_S7_3.bank",
  "9SV-BAT12-04-3": "Voice_Default_S7_3.bank",
  "9SV-BAT12-04-4": "Voice_Default_S7_3.bank",
  "9SV-BAT12-04-5-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-05-1": "Voice_Default_S7_3.bank",
  "9SV-BAT12-05-2": "Voice_Default_S7_3.bank",
  "9SV-BAT12-05-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-05-3": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR1-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR1-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR1-2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR2-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR2-3-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR3-1": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR3-1-03": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR3-7": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR3-7-01": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR4-1": "Voice_Default_S7_3.bank",
  "9SV-BAT12-BR4-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT13-03-01": "Voice_Default_S7_3.bank",
  "9SV-BAT13-05": "Voice_Default_S7_3.bank",
  "9SV-BAT13-06": "Voice_Default_S7_3.bank",
  "9SV-BAT13-06-01": "Voice_Default_S7_3.bank",
  "9SV-BAT13-06-02": "Voice_Default_S7_3.bank",
  "9SV-BAT13-07": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR1-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR1-2": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR1-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR2-1": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR2-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR3-1": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR3-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT13-BR3-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT14-03": "Voice_Default_S7_3.bank",
  "9SV-BAT14-03-1": "Voice_Default_S7_3.bank",
  "9SV-BAT14-03-2": "Voice_Default_S7_3.bank",
  "9SV-BAT14-03-3": "Voice_Default_S7_3.bank",
  "9SV-BAT14-BR1-1": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR1-1-02": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR1-1-03": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR2-1": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR2-1-01": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR2-1-03": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR2-2-01": "Voice_Default_S7_2.bank",
  "9SV-BAT14-BR3-2": "Voice_Default_S7_2.bank",
  "9SV-BAT15-01": "Voice_Default_S7_3.bank",
  "9SV-BAT15-04-01": "Voice_Default_S7_3.bank",
  "9SV-BAT15-05": "Voice_Default_S7_3.bank",
  "9SV-BAT15-06-2": "Voice_Default_S7_3.bank",
  "9SV-BAT15-07": "Voice_Default_S7_3.bank",
  "9SV-BAT15-09": "Voice_Default_S7_3.bank",
  "9SV-BAT15-11-01": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR1-2": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR1-3": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR2-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR2-1-03": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR2-2": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR3-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT15-BR3-4-01": "Voice_Default_S7_3.bank",
  "9SV-BAT16-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-05-1": "Voice_Default_S7_1.bank",
  "9SV-BAT16-05-2": "Voice_Default_S7_1.bank",
  "9SV-BAT16-05-3-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-05-4-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-05-5-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-06-1": "Voice_Default_S7_1.bank",
  "9SV-BAT16-06-2": "Voice_Default_S7_1.bank",
  "9SV-BAT16-06-6-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-07": "Voice_Default_S7_1.bank",
  "9SV-BAT16-08": "Voice_Default_S7_1.bank",
  "9SV-BAT16-09": "Voice_Default_S7_1.bank",
  "9SV-BAT16-13-1": "Voice_Default_S7_3.bank",
  "9SV-BAT16-13-4-01": "Voice_Default_S7_3.bank",
  "9SV-BAT16-14-1": "Voice_Default_S7_3.bank",
  "9SV-BAT16-15": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR1-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR1-04": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR1-05": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR2-1-01": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR2-2-02": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR2-2-03": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR3-1-04": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR3-3-02": "Voice_Default_S7_1.bank",
  "9SV-BAT16-BR4-2": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR4-3": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR5-1": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR5-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR5-2": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR6-2-05": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR6-3-01": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR6-3-03": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR6-3-05": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR7-1": "Voice_Default_S7_3.bank",
  "9SV-BAT16-BR7-2": "Voice_Default_S7_3.bank",
  "9SV-BAT17-03": "Voice_Default_S7_3.bank",
  "9SV-BAT17-04": "Voice_Default_S7_3.bank",
  "9SV-BAT17-05": "Voice_Default_S7_3.bank",
  "9SV-BAT17-07": "Voice_Default_S7_3.bank",
  "9SV-BAT17-08": "Voice_Default_S7_3.bank",
  "9SV-BAT17-09": "Voice_Default_S7_3.bank",
  "9SV-BAT17-19": "Voice_Default_S7_3.bank",
  "9SV-BAT17-20": "Voice_Default_S7_3.bank",
  "9SV-BAT17-21": "Voice_Default_S7_3.bank",
  "9SV-BAT17-22": "Voice_Default_S7_3.bank",
  "9SV-BAT17-23": "Voice_Default_S7_3.bank",
  "9SV-BAT17-24": "Voice_Default_S7_3.bank",
  "9SV-BAT17-28": "Voice_Default_S7_3.bank",
  "9SV-BAT17-29": "Voice_Default_S7_3.bank",
  "9SV-BAT17-30": "Voice_Default_S7_3.bank",
  "9SV-BAT17-31": "Voice_Default_S7_3.bank",
  "9SV-BAT17-32": "Voice_Default_S7_3.bank",
  "9SV-BAT17-35": "Voice_Default_S7_3.bank",
  "9SV-BAT17-36": "Voice_Default_S7_3.bank",
  "9SV-BAT17-38": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-1-03": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-1-04": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-3-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-3-02": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR1-3-03": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR2-1": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR2-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR2-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR2-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR2-4-01": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR3-1-06": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR3-2-08": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR4-2": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR4-2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT17-BR5-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT18-01": "Voice_Default_S7_2.bank",
  "9SV-BAT18-02": "Voice_Default_S7_2.bank",
  "9SV-BAT18-03": "Voice_Default_S7_2.bank",
  "9SV-BAT18-04": "Voice_Default_S7_2.bank",
  "9SV-BAT18-05": "Voice_Default_S7_2.bank",
  "9SV-BAT18-06": "Voice_Default_S7_2.bank",
  "9SV-BAT18-07": "Voice_Default_S7_2.bank",
  "9SV-BAT18-11": "Voice_Default_S7_2.bank",
  "9SV-BAT18-12": "Voice_Default_S7_2.bank",
  "9SV-BAT18-13-1": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR1-1": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR1-1-02": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR1-1-03": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR1-1-04": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-1": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-1-01": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-1-02": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-1-03": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-1-04": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-2": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-3": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR2-3-04": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR3-1-01": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR3-2": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR3-3": "Voice_Default_S7_2.bank",
  "9SV-BAT18-BR3-3-01": "Voice_Default_S7_2.bank",
  "9SV-BAT2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-2": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-2-03": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-3-03": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-4": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR1-4-03": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR2-1": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR2-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR2-3": "Voice_Default_S7_3.bank",
  "9SV-BAT2-BR2-4-03": "Voice_Default_S7_3.bank",
  "9SV-BAT3-06_1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-06_2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-06_2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-06_3": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR1-1-06": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR1-2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR1-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR1-2-06": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR2-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR2-2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR2-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR2-2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-3": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-3-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR4-3-02": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR5-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR6-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR6-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR6-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR6-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR7-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR7-2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR7-3": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR8-1": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR8-2": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR8-3-01": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR8-4": "Voice_Default_S7_3.bank",
  "9SV-BAT3-BR9-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT4-03": "Voice_Default_S7_1.bank",
  "9SV-BAT4-04": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_1-01": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_1-02": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_1-03": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_2": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_2-02": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_2-03": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_2-04": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_2-05": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_3-01": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_3-02": "Voice_Default_S7_1.bank",
  "9SV-BAT4-BR_3-04": "Voice_Default_S7_1.bank",
  "9SV-BAT5-01": "Voice_Default_S7_3.bank",
  "9SV-BAT5-04": "Voice_Default_S7_3.bank",
  "9SV-BAT5-05": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR1-1-05": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR1-1-06": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR2-2": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR2-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR2-2-02": "Voice_Default_S7_3.bank",
  "9SV-BAT5-BR2-3-02": "Voice_Default_S7_3.bank",
  "9SV-BAT6-07": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR1-2": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR1-3": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR2-2": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-1": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-3": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-5": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-5-01": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-6": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-7": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR3-8": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR4-11": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR4-4": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR4-6": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR4-7": "Voice_Default_S7_3.bank",
  "9SV-BAT6-BR4-9": "Voice_Default_S7_3.bank",
  "9SV-BAT7-00-01": "Voice_Default_S7_1.bank",
  "9SV-BAT7-00-04": "Voice_Default_S7_1.bank",
  "9SV-BAT7-00-05": "Voice_Default_S7_1.bank",
  "9SV-BAT7-01-2-02": "Voice_Default_S7_1.bank",
  "9SV-BAT7-01-5-01": "Voice_Default_S7_1.bank",
  "9SV-BAT7-02": "Voice_Default_S7_1.bank",
  "9SV-BAT7-03": "Voice_Default_S7_1.bank",
  "9SV-BAT7-03-01": "Voice_Default_S7_1.bank",
  "9SV-BAT7-04": "Voice_Default_S7_1.bank",
  "9SV-BAT7-05": "Voice_Default_S7_1.bank",
  "9SV-BAT7-06": "Voice_Default_S7_1.bank",
  "9SV-BAT7-07": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR1-1-01": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR1-1-04": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR1-2": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR1-2-04": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR2-2-02": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR2-3": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR2-3-03": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR3-1-02": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR3-2-02": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR3-3-01": "Voice_Default_S7_1.bank",
  "9SV-BAT7-BR3-3-02": "Voice_Default_S7_1.bank",
  "9SV-BAT8-06-1": "Voice_Default_S7_3.bank",
  "9SV-BAT8-06-3": "Voice_Default_S7_3.bank",
  "9SV-BAT8-06-4-01": "Voice_Default_S7_3.bank",
  "9SV-BAT8-07-1": "Voice_Default_S7_3.bank",
  "9SV-BAT8-08": "Voice_Default_S7_3.bank",
  "9SV-BAT8-12": "Voice_Default_S7_3.bank",
  "9SV-BAT8-12-01": "Voice_Default_S7_3.bank",
  "9SV-BAT8-13": "Voice_Default_S7_3.bank",
  "9SV-BAT8-14-1": "Voice_Default_S7_3.bank",
  "9SV-BAT8-14-2": "Voice_Default_S7_3.bank",
  "9SV-BAT8-15": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR1-1": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR1-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR1-1-04": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR1-1-06": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR2-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-1": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-1-02": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-1-05": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-1-06": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-2-04": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-2-07": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-2-09": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR3-2-10": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR4-1-01": "Voice_Default_S7_3.bank",
  "9SV-BAT8-BR5-2-01": "Voice_Default_S7_3.bank",
  "9SV-BAT9-01": "Voice_Default_S7_3.bank",
  "9SV-BAT9-02": "Voice_Default_S7_3.bank",
  "9SV-BAT9-03": "Voice_Default_S7_3.bank",
  "9SV-BAT9-04": "Voice_Default_S7_3.bank",
  "9SV-BAT9-05": "Voice_Default_S7_3.bank",
  "9SV-BAT9-06": "Voice_Default_S7_3.bank",
  "9SV-BAT9-07": "Voice_Default_S7_3.bank",
  "9SV-BAT9-08": "Voice_Default_S7_3.bank",
  "9SV-BAT9-09": "Voice_Default_S7_3.bank",
  "9SV-BAT9-11": "Voice_Default_S7_3.bank",
  "9SV-BAT9-12": "Voice_Default_S7_3.bank",
  "9SV-BAT9-13": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-01": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-02": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-03": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-05": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-06": "Voice_Default_S7_3.bank",
  "9SV-BAT99-02-07": "Voice_Default_S7_3.bank",
  "9SV-EVENT1-BOSS-01": "Voice_Default_S7_4.bank",
  "9SV-EVENT1-BOSS-02": "Voice_Default_S7_4.bank",
  "9SV-EVENT1-BOSS-03": "Voice_Default_S7_4.bank",
  "9SV-EVENT1-BOSS-07": "Voice_Default_S7_4.bank",
  "9SV-EVENT1-BOSS-08": "Voice_Default_S7_4.bank",
  "9SV-EVENT1-BOSS-09_BLACKBEAST": "Voice_Default_S7_4.bank",
  "battle_8099_s1_1-06": "Voice_Default_S3_2.bank",
  "battle_8099_s2_1-01": "Voice_Default_S3_2.bank",
  "battle_8099_s2_1-02": "Voice_Default_S3_2.bank",
  "battle_8099_s2_2-01": "Voice_Default_S3_2.bank",
  "battle_8099_s2_2-02": "Voice_Default_S3_2.bank",
  "battle_8099_s3_1-01": "Voice_Default_S3_2.bank",
  "battle_8099_s3_1-02": "Voice_Default_S3_2.bank",
  "battle_8099_s3_1-03": "Voice_Default_S3_2.bank",
  "battle_8099_s3_1-05": "Voice_Default_S3_2.bank",
  "battle_8099_s3_1-06": "Voice_Default_S3_2.bank",
  "battle_8099_s4_1-01": "Voice_Default_S3_2.bank",
  "battle_8099_s4_1-03": "Voice_Default_S3_2.bank",
  "battle_8099_s4_1-04": "Voice_Default_S3_2.bank",
  "battle_8099_s5_1-01": "Voice_Default_S3_2.bank",
  "battle_8099_s5_1-02": "Voice_Default_S3_2.bank",
  "battle_add_10710_1": "Voice_Default_S4_4.bank",
  "battle_add_10710_2": "Voice_Default_S4_4.bank",
  "battle_add_10710_3": "Voice_Default_S4_4.bank",
  "battle_break_10215_1": "Voice_Default_S7_3.bank",
  "battle_break_10314_1": "Voice_Default_S7_2.bank",
  "battle_break_10401_1": "Voice_Default_0.bank",
  "battle_break_10701_1": "Voice_Default_0.bank",
  "battle_break_10710_1": "Voice_Default_S4_4.bank",
  "battle_break_10915_1": "Voice_Default_S7_4.bank",
  "battle_break_11009_1": "Voice_Default_S4_3.bank",
  "battle_break_11016_1": "Voice_Default_S8_3.bank",
  "battle_break_11016_2": "Voice_Default_S8_3.bank",
  "battle_break_30501_1": "Voice_Default_S7_4.bank",
  "battle_c_8106_1": "Voice_Default_S3_3.bank",
  "battle_c_8106_2": "Voice_Default_S3_3.bank",
  "battle_c_8106_3": "Voice_Default_S3_3.bank",
  "battle_dead_10215_1": "Voice_Default_S7_3.bank",
  "battle_dead_10314_1": "Voice_Default_S7_2.bank",
  "battle_dead_10710_1": "Voice_Default_S4_4.bank",
  "battle_dead_10915_1": "Voice_Default_S7_4.bank",
  "battle_dead_11009_1": "Voice_Default_S4_3.bank",
  "battle_dead_11009_2": "Voice_Default_S4_3.bank",
  "battle_dead_11016_1": "Voice_Default_S8_3.bank",
  "battle_dead_11016_2": "Voice_Default_S8_3.bank",
  "battle_dead_30501_1": "Voice_Default_S7_4.bank",
  "battle_endcommand_10215_1": "Voice_Default_S7_3.bank",
  "battle_endcommand_10314_1": "Voice_Default_S7_2.bank",
  "battle_endcommand_10401_1": "Voice_Default_0.bank",
  "battle_endcommand_10701_1": "Voice_Default_0.bank",
  "battle_endcommand_10710_1": "Voice_Default_S4_4.bank",
  "battle_endcommand_10915_1": "Voice_Default_S7_4.bank",
  "battle_endcommand_11009_1": "Voice_Default_S4_3.bank",
  "battle_endcommand_11009_2": "Voice_Default_S4_3.bank",
  "battle_endcommand_11016_1": "Voice_Default_S8_3.bank",
  "battle_endcommand_11016_2": "Voice_Default_S8_3.bank",
  "battle_endcommand_30501_1": "Voice_Default_S7_4.bank",
  "battle_enemy_break_10215_1": "Voice_Default_S7_3.bank",
  "battle_enemy_break_10314_1": "Voice_Default_S7_2.bank",
  "battle_enemy_break_10401_1": "Voice_Default_0.bank",
  "battle_enemy_break_10701_1": "Voice_Default_0.bank",
  "battle_enemy_break_10710_1": "Voice_Default_S4_4.bank",
  "battle_enemy_break_10915_1": "Voice_Default_S7_4.bank",
  "battle_enemy_break_11009_1": "Voice_Default_S4_3.bank",
  "battle_enemy_break_11016_1": "Voice_Default_S8_3.bank",
  "battle_enemy_break_11016_2": "Voice_Default_S8_3.bank",
  "battle_kill_10215_1": "Voice_Default_S7_3.bank",
  "battle_kill_10314_1": "Voice_Default_S7_2.bank",
  "battle_kill_10401_1": "Voice_Default_0.bank",
  "battle_kill_10701_1": "Voice_Default_0.bank",
  "battle_kill_10710_1": "Voice_Default_S4_4.bank",
  "battle_kill_10915_1": "Voice_Default_S7_4.bank",
  "battle_kill_11009_1": "Voice_Default_S4_3.bank",
  "battle_kill_11009_2": "Voice_Default_S4_3.bank",
  "battle_kill_11016_1": "Voice_Default_S8_3.bank",
  "battle_kill_11016_2": "Voice_Default_S8_3.bank",
  "battle_kill_30501_1": "Voice_Default_S7_4.bank",
  "battle_killheath_8173_1": "Voice_Default_S4_3.bank",
  "battle_killheath_8173_1-01": "Voice_Default_S4_3.bank",
  "battle_killheath_8173_2": "Voice_Default_S4_3.bank",
  "battle_killheath_8173_3": "Voice_Default_S4_3.bank",
  "battle_order_attack_8106_1": "Voice_Default_S3_3.bank",
  "battle_order_attack_8106_1-01": "Voice_Default_S3_3.bank",
  "battle_order_attack_8106_1-02": "Voice_Default_S3_3.bank",
  "battle_order_defence_8106_1": "Voice_Default_S3_3.bank",
  "battle_order_defence_8106_1-01": "Voice_Default_S3_3.bank",
  "battle_order_defence_8106_1-02": "Voice_Default_S3_3.bank",
  "battle_p_8173_1-01": "Voice_Default_S4_2.bank",
  "battle_react_10710_1": "Voice_Default_S4_4.bank",
  "battle_react_10710_2": "Voice_Default_S4_4.bank",
  "battle_react_10710_3": "Voice_Default_S4_4.bank",
  "battle_react_10710_4": "Voice_Default_S4_4.bank",
  "battle_react_10710_5": "Voice_Default_S4_4.bank",
  "battle_react_10710_6": "Voice_Default_S4_4.bank",
  "battle_react_10710_7": "Voice_Default_S4_4.bank",
  "battle_react_400005_1": "Voice_Default_S6_4.bank",
  "battle_react_400005_10": "Voice_Default_S6_4.bank",
  "battle_react_400005_101": "Voice_Default_S6_4.bank",
  "battle_react_400005_102": "Voice_Default_S6_4.bank",
  "battle_react_400005_11": "Voice_Default_S6_4.bank",
  "battle_react_400005_2": "Voice_Default_S6_4.bank",
  "battle_react_400005_201": "Voice_Default_S6_4.bank",
  "battle_react_400005_202": "Voice_Default_S6_4.bank",
  "battle_react_400005_3": "Voice_Default_S6_4.bank",
  "battle_react_400005_301": "Voice_Default_S6_4.bank",
  "battle_react_400005_302": "Voice_Default_S6_4.bank",
  "battle_react_400005_303": "Voice_Default_S6_4.bank",
  "battle_react_400005_304": "Voice_Default_S6_4.bank",
  "battle_react_400005_305": "Voice_Default_S6_4.bank",
  "battle_react_400005_4": "Voice_Default_S6_4.bank",
  "battle_react_400005_401": "Voice_Default_S6_4.bank",
  "battle_react_400005_402": "Voice_Default_S6_4.bank",
  "battle_react_400005_5": "Voice_Default_S6_4.bank",
  "battle_react_400005_501": "Voice_Default_S6_4.bank",
  "battle_react_400005_6": "Voice_Default_S6_4.bank",
  "battle_react_400005_7": "Voice_Default_S6_4.bank",
  "battle_react_400005_8": "Voice_Default_S6_4.bank",
  "battle_react_400005_9": "Voice_Default_S6_4.bank",
  "battle_s0_10710_4": "Voice_Default_S4_4.bank",
  "battle_s1_11016_2_1-01": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_1-02": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_1-03": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_1-05": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_2-01": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_2-02": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_2-03": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_2-04": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_2-05": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_3": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_3-01": "Voice_Default_S8_3.bank",
  "battle_s1_11016_2_3-04": "Voice_Default_S8_3.bank",
  "battle_s1_8105_1": "Voice_Default_S3_3.bank",
  "battle_s1_8105_2": "Voice_Default_S3_3.bank",
  "battle_s1_8105_4": "Voice_Default_S3_3.bank",
  "battle_s1_8105_5": "Voice_Default_S3_3.bank",
  "battle_s1_8105_6": "Voice_Default_S3_3.bank",
  "battle_s1_8106_1": "Voice_Default_S3_3.bank",
  "battle_s1_8106_1-02": "Voice_Default_S3_3.bank",
  "battle_s1_8106_2": "Voice_Default_S3_3.bank",
  "battle_s1_8106_2-02": "Voice_Default_S3_3.bank",
  "battle_s1_8173_1-00": "Voice_Default_S4_2.bank",
  "battle_s1_8173_1-01": "Voice_Default_S4_2.bank",
  "battle_s1_8173_1-2": "Voice_Default_S4_2.bank",
  "battle_s1_8173_1-3": "Voice_Default_S4_3.bank",
  "battle_s1_8173_1-8": "Voice_Default_S4_3.bank",
  "battle_s1_8173_1-9": "Voice_Default_S4_2.bank",
  "battle_s1_8173_2": "Voice_Default_S4_3.bank",
  "battle_s1_8173_2-1": "Voice_Default_S4_2.bank",
  "battle_s1_8173_2-2": "Voice_Default_S4_2.bank",
  "battle_s1_8173_2-4": "Voice_Default_S4_2.bank",
  "battle_s2_10215_1_1": "Voice_Default_S7_3.bank",
  "battle_s2_10215_1_3-02": "Voice_Default_S7_3.bank",
  "battle_s2_10215_1_4": "Voice_Default_S7_3.bank",
  "battle_s2_10215_1_4-01": "Voice_Default_S7_3.bank",
  "battle_s2_10215_1_4-02": "Voice_Default_S7_3.bank",
  "battle_s2_10215_1_6-02": "Voice_Default_S7_3.bank",
  "battle_s2_10401_1_1": "Voice_Default_0.bank",
  "battle_s2_10401_1_2": "Voice_Default_0.bank",
  "battle_s2_10508_1_1-01": "Voice_Default_S3_4.bank",
  "battle_s2_10508_1_2": "Voice_Default_S3_4.bank",
  "battle_s2_10508_1_2-01": "Voice_Default_S3_4.bank",
  "battle_s2_10508_1_3": "Voice_Default_S3_4.bank",
  "battle_s2_10702_1_1": "Voice_Default_0.bank",
  "battle_s2_10710_1_1": "Voice_Default_S4_4.bank",
  "battle_s2_10710_1_1-01": "Voice_Default_S4_4.bank",
  "battle_s2_10710_1_1_txt-01": "Voice_Default_S4_4.bank",
  "battle_s2_10710_1_2": "Voice_Default_S4_4.bank",
  "battle_s2_10710_1_2-01": "Voice_Default_S4_4.bank",
  "battle_s2_10710_ride_1": "Voice_Default_S4_4.bank",
  "battle_s2_10915_1_1-04": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_1-06": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_2-01": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_2-03": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_2-04": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_2-05": "Voice_Default_S7_4.bank",
  "battle_s2_10915_1_2-06": "Voice_Default_S7_4.bank",
  "battle_s2_11009_2_1-02": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_2": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_2-02": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_3": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_3-01": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_3-03": "Voice_Default_S4_3.bank",
  "battle_s2_11009_2_4": "Voice_Default_S4_3.bank",
  "battle_s2_11016_1_b": "Voice_Default_S8_3.bank",
  "battle_s2_11016_2_1": "Voice_Default_S8_3.bank",
  "battle_s2_11016_2_2": "Voice_Default_S8_3.bank",
  "battle_s2_11016_2_3": "Voice_Default_S8_3.bank",
  "battle_s2_11016_2_4": "Voice_Default_S8_3.bank",
  "battle_s2_30501_1_1-01": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_1-02": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_1-04": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_1-05": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_2-01": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_2-03": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_2-04": "Voice_Default_S7_4.bank",
  "battle_s2_30501_1_2-05": "Voice_Default_S7_4.bank",
  "battle_s2_400025_1": "Voice_Default_S7_3.bank",
  "battle_s2_400025_3": "Voice_Default_S7_3.bank",
  "battle_s2_400025_6": "Voice_Default_S7_3.bank",
  "battle_s2_400025_9": "Voice_Default_S7_3.bank",
  "battle_s2_400026_1": "Voice_Default_S7_3.bank",
  "battle_s2_400026_2": "Voice_Default_S7_3.bank",
  "battle_s2_400026_4": "Voice_Default_S7_3.bank",
  "battle_s2_400026_5": "Voice_Default_S7_3.bank",
  "battle_s2_400026_8": "Voice_Default_S7_3.bank",
  "battle_s2_400027_1": "Voice_Default_S7_3.bank",
  "battle_s2_400027_2": "Voice_Default_S7_3.bank",
  "battle_s2_400028_1": "Voice_Default_S7_3.bank",
  "battle_s2_400028_3": "Voice_Default_S7_3.bank",
  "battle_s2_400028_5": "Voice_Default_S7_3.bank",
  "battle_s2_400028_6": "Voice_Default_S7_3.bank",
  "battle_s2_400028_8": "Voice_Default_S7_3.bank",
  "battle_s2_400029_1": "Voice_Default_S7_3.bank",
  "battle_s2_400029_2": "Voice_Default_S7_3.bank",
  "battle_s2_400029_4": "Voice_Default_S7_3.bank",
  "battle_s2_400029_6": "Voice_Default_S7_3.bank",
  "battle_s2_400029_7": "Voice_Default_S7_3.bank",
  "battle_s2_400030_1": "Voice_Default_S7_3.bank",
  "battle_s2_400030_2": "Voice_Default_S7_3.bank",
  "battle_s2_400030_3": "Voice_Default_S7_3.bank",
  "battle_s2_400030_4": "Voice_Default_S7_3.bank",
  "battle_s2_400030_5": "Voice_Default_S7_3.bank",
  "battle_s2_400030_6": "Voice_Default_S7_3.bank",
  "battle_s2_400031_1": "Voice_Default_S7_3.bank",
  "battle_s2_400031_11": "Voice_Default_S7_3.bank",
  "battle_s2_400031_12": "Voice_Default_S7_3.bank",
  "battle_s2_400031_15": "Voice_Default_S7_3.bank",
  "battle_s2_400031_4": "Voice_Default_S7_3.bank",
  "battle_s2_400031_8": "Voice_Default_S7_3.bank",
  "battle_s2_400032_1": "Voice_Default_S7_3.bank",
  "battle_s2_400032_4": "Voice_Default_S7_3.bank",
  "battle_s2_400032_5": "Voice_Default_S7_3.bank",
  "battle_s2_400032_6": "Voice_Default_S7_3.bank",
  "battle_s2_400032_7": "Voice_Default_S7_3.bank",
  "battle_s2_400032_8": "Voice_Default_S7_3.bank",
  "battle_s2_400033_1": "Voice_Default_S7_3.bank",
  "battle_s2_400033_2": "Voice_Default_S7_3.bank",
  "battle_s2_400033_3": "Voice_Default_S7_3.bank",
  "battle_s2_400033_4": "Voice_Default_S7_3.bank",
  "battle_s2_400034_1": "Voice_Default_S7_3.bank",
  "battle_s2_400034_10": "Voice_Default_S7_3.bank",
  "battle_s2_400034_2": "Voice_Default_S7_3.bank",
  "battle_s2_400034_3": "Voice_Default_S7_3.bank",
  "battle_s2_400034_6": "Voice_Default_S7_3.bank",
  "battle_s2_400035_1": "Voice_Default_S7_3.bank",
  "battle_s2_400035_10": "Voice_Default_S7_3.bank",
  "battle_s2_400035_11": "Voice_Default_S7_3.bank",
  "battle_s2_400035_12": "Voice_Default_S7_3.bank",
  "battle_s2_400035_2": "Voice_Default_S7_3.bank",
  "battle_s2_400035_4": "Voice_Default_S7_3.bank",
  "battle_s2_400035_5": "Voice_Default_S7_3.bank",
  "battle_s2_400035_6": "Voice_Default_S7_3.bank",
  "battle_s2_400035_7": "Voice_Default_S7_3.bank",
  "battle_s2_400035_8": "Voice_Default_S7_3.bank",
  "battle_s2_400035_9": "Voice_Default_S7_3.bank",
  "battle_s2_400036_1": "Voice_Default_S7_3.bank",
  "battle_s2_400036_3": "Voice_Default_S7_3.bank",
  "battle_s2_400036_4": "Voice_Default_S7_3.bank",
  "battle_s2_400036_5": "Voice_Default_S7_3.bank",
  "battle_s2_8105_1": "Voice_Default_S3_3.bank",
  "battle_s2_8105_2": "Voice_Default_S3_3.bank",
  "battle_s2_8105_2-01": "Voice_Default_S3_3.bank",
  "battle_s2_8106_2": "Voice_Default_S3_3.bank",
  "battle_s2_8173_3": "Voice_Default_S4_3.bank",
  "battle_s2_8173_3-02": "Voice_Default_S4_3.bank",
  "battle_s2_8173_3-08": "Voice_Default_S4_3.bank",
  "battle_s2_8173_3-09": "Voice_Default_S4_3.bank",
  "battle_s3_10211_1_4-02": "Voice_Default_S5_4.bank",
  "battle_s3_10215_1_1": "Voice_Default_S7_3.bank",
  "battle_s3_10215_1_2-02": "Voice_Default_S7_3.bank",
  "battle_s3_10215_1_3": "Voice_Default_S7_3.bank",
  "battle_s3_10215_1_3-01": "Voice_Default_S7_3.bank",
  "battle_s3_10314_1_1-01": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_1-02": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_2": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_2-01": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_2-02": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_2-03": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_3": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_3-01": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_3-02": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_3-03": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_4": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_4-01": "Voice_Default_S7_2.bank",
  "battle_s3_10314_1_4-02": "Voice_Default_S7_2.bank",
  "battle_s3_10401_1_1": "Voice_Default_0.bank",
  "battle_s3_10401_1_2": "Voice_Default_0.bank",
  "battle_s3_10508_1_1-01": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_1-02": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_2-01": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_2-02": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_3-02": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_3-03": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_4": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_4-03": "Voice_Default_S3_4.bank",
  "battle_s3_10508_1_5": "Voice_Default_S3_4.bank",
  "battle_s3_10701_1_2": "Voice_Default_0.bank",
  "battle_s3_10701_1_3": "Voice_Default_0.bank",
  "battle_s3_10701_1_4": "Voice_Default_0.bank",
  "battle_s3_10701_1_6": "Voice_Default_0.bank",
  "battle_s3_10710_1_1": "Voice_Default_S4_4.bank",
  "battle_s3_10710_1_1-01": "Voice_Default_S4_4.bank",
  "battle_s3_10710_1_1_txt": "Voice_Default_S4_4.bank",
  "battle_s3_10710_1_1_txt-01": "Voice_Default_S4_4.bank",
  "battle_s3_10710_down_1": "Voice_Default_S4_4.bank",
  "battle_s3_10710_large_2": "Voice_Default_S4_4.bank",
  "battle_s3_10710_large_3": "Voice_Default_S4_4.bank",
  "battle_s3_10710_ride_1": "Voice_Default_S4_4.bank",
  "battle_s3_10710_ride_4": "Voice_Default_S4_4.bank",
  "battle_s3_10915_1_1": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_2": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_2-03": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_3-01": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_3-03": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_4-02": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_4-03": "Voice_Default_S7_4.bank",
  "battle_s3_10915_1_5": "Voice_Default_S7_4.bank",
  "battle_s3_11001_1_2": "Voice_Default_0.bank",
  "battle_s3_11009_1_1": "Voice_Default_S4_3.bank",
  "battle_s3_11009_1_2": "Voice_Default_S4_3.bank",
  "battle_s3_11009_2_1": "Voice_Default_S4_3.bank",
  "battle_s3_11009_2_2": "Voice_Default_S4_3.bank",
  "battle_s3_11016_1_1": "Voice_Default_S8_3.bank",
  "battle_s3_11016_1_2": "Voice_Default_S8_3.bank",
  "battle_s3_11016_1_3": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_1": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_1-01": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_2": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_2-01": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_3": "Voice_Default_S8_3.bank",
  "battle_s3_11016_2_3-01": "Voice_Default_S8_3.bank",
  "battle_s3_30501_1": "Voice_Default_S7_4.bank",
  "battle_s3_30501_2": "Voice_Default_S7_4.bank",
  "battle_s3_400025_1": "Voice_Default_S7_3.bank",
  "battle_s3_400026_1": "Voice_Default_S7_3.bank",
  "battle_s3_400027_1": "Voice_Default_S7_3.bank",
  "battle_s3_400028_1": "Voice_Default_S7_3.bank",
  "battle_s3_400029_1": "Voice_Default_S7_3.bank",
  "battle_s3_400030_1": "Voice_Default_S7_3.bank",
  "battle_s3_400031_1": "Voice_Default_S7_3.bank",
  "battle_s3_400032_1": "Voice_Default_S7_3.bank",
  "battle_s3_400033_1": "Voice_Default_S7_3.bank",
  "battle_s3_400034_1": "Voice_Default_S7_3.bank",
  "battle_s3_400035_1": "Voice_Default_S7_3.bank",
  "battle_s3_400036_1": "Voice_Default_S7_3.bank",
  "battle_s3_8105_1-01": "Voice_Default_S3_3.bank",
  "battle_s3_8105_2-01": "Voice_Default_S3_3.bank",
  "battle_s3_8105_3-01": "Voice_Default_S3_3.bank",
  "battle_s3_8106_2": "Voice_Default_S3_3.bank",
  "battle_s3_8106_2-01": "Voice_Default_S3_3.bank",
  "battle_s3_8106_2-02": "Voice_Default_S3_3.bank",
  "battle_s4_8106_1-02": "Voice_Default_S3_3.bank",
  "battle_s4_8106_2": "Voice_Default_S3_3.bank",
  "battle_s4_8106_2-01": "Voice_Default_S3_3.bank",
  "battle_s4_8173_1": "Voice_Default_S4_3.bank",
  "battle_s4_8173_1-01": "Voice_Default_S4_3.bank",
  "battle_s4_8173_1-03": "Voice_Default_S4_3.bank",
  "battle_s4_8173_1-04": "Voice_Default_S4_3.bank",
  "battle_s5_8106_2-01": "Voice_Default_S3_3.bank",
  "battle_s5_8173_1-01": "Voice_Default_S4_3.bank",
  "battle_select_10215_1": "Voice_Default_S7_3.bank",
  "battle_select_10314_1": "Voice_Default_S7_2.bank",
  "battle_select_10401_1": "Voice_Default_0.bank",
  "battle_select_10701_1": "Voice_Default_0.bank",
  "battle_select_10710_1": "Voice_Default_S4_4.bank",
  "battle_select_10710_2": "Voice_Default_S4_4.bank",
  "battle_select_10710_3": "Voice_Default_S4_4.bank",
  "battle_select_10915_1": "Voice_Default_S7_4.bank",
  "battle_select_11009_1": "Voice_Default_S4_3.bank",
  "battle_select_11016_1": "Voice_Default_S8_3.bank",
  "battle_select_11016_2": "Voice_Default_S8_3.bank",
  "battle_select_30501_1": "Voice_Default_S7_4.bank",
  "battle_selection2_8105_1-01": "Voice_Default_S3_3.bank",
  "battle_special_10215_1": "Voice_Default_S7_3.bank",
  "battle_special_10215_2": "Voice_Default_S7_3.bank",
  "battle_special_10215_3": "Voice_Default_S7_3.bank",
  "battle_special_10314_1": "Voice_Default_S7_2.bank",
  "battle_special_10314_2": "Voice_Default_S7_2.bank",
  "battle_special_10314_2-01": "Voice_Default_S7_2.bank",
  "battle_special_10314_3": "Voice_Default_S7_2.bank",
  "battle_special_10314_4": "Voice_Default_S7_2.bank",
  "battle_special_10314_5": "Voice_Default_S7_2.bank",
  "battle_special_10314_6": "Voice_Default_S7_2.bank",
  "battle_special_10314_7": "Voice_Default_S7_2.bank",
  "battle_special_10915_1_1": "Voice_Default_S7_4.bank",
  "battle_special_10915_1_2": "Voice_Default_S7_4.bank",
  "battle_special_10915_1_3": "Voice_Default_S7_4.bank",
  "battle_special_10915_2_1": "Voice_Default_S7_4.bank",
  "battle_special_10915_2_2": "Voice_Default_S7_4.bank",
  "battle_special_10915_2_3": "Voice_Default_S7_4.bank",
  "battle_special_10915_3": "Voice_Default_S7_4.bank",
  "battle_special_10915_4": "Voice_Default_S7_4.bank",
  "battle_special_10915_5": "Voice_Default_S7_4.bank",
  "battle_special_11009_1": "Voice_Default_S4_3.bank",
  "battle_special_11009_10": "Voice_Default_S7_4.bank",
  "battle_special_11009_2": "Voice_Default_S4_3.bank",
  "battle_special_11009_3": "Voice_Default_S7_4.bank",
  "battle_special_11009_4": "Voice_Default_S7_4.bank",
  "battle_special_11009_5": "Voice_Default_S7_4.bank",
  "battle_special_11009_6": "Voice_Default_S7_4.bank",
  "battle_special_11009_7": "Voice_Default_S7_4.bank",
  "battle_special_11009_8": "Voice_Default_S7_4.bank",
  "battle_special_11009_9": "Voice_Default_S7_4.bank",
  "battle_special_11016_10_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_10_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_11": "Voice_Default_S8_3.bank",
  "battle_special_11016_12_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_12_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_13": "Voice_Default_S8_3.bank",
  "battle_special_11016_14_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_14_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_1_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_1_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_2_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_2_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_3": "Voice_Default_S8_3.bank",
  "battle_special_11016_4_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_4_b": "Voice_Default_S8_3.bank",
  "battle_special_11016_5": "Voice_Default_S8_3.bank",
  "battle_special_11016_6": "Voice_Default_S8_3.bank",
  "battle_special_11016_7": "Voice_Default_S8_3.bank",
  "battle_special_11016_8": "Voice_Default_S8_3.bank",
  "battle_special_11016_9_a": "Voice_Default_S8_3.bank",
  "battle_special_11016_9_b_1": "Voice_Default_S8_3.bank",
  "battle_special_11016_9_b_2": "Voice_Default_S8_3.bank",
  "battle_special_8175_3-01": "Voice_Default_S4_3.bank",
  "battle_special_8175_3-02": "Voice_Default_S4_3.bank",
  "battle_special_8175_3-03": "Voice_Default_S4_3.bank",
  "special_01_s2_1-02": "Voice_Default_S5_4.bank",
  "special_01_s2_1-04": "Voice_Default_S5_4.bank",
  "special_01_s2_2-01": "Voice_Default_S5_4.bank",
  "special_01_s3_1-02": "Voice_Default_S5_4.bank",
  "special_01_s3_2-01": "Voice_Default_S5_4.bank",
  "special_01_s3_3-01": "Voice_Default_S5_4.bank",
  "special_01_s3_4": "Voice_Default_S5_4.bank",
  "special_02_s2_2": "Voice_Default_S5_4.bank",
  "special_02_s2_2-01": "Voice_Default_S5_4.bank",
  "special_02_s2_2-02": "Voice_Default_S5_4.bank",
  "special_02_s3-01": "Voice_Default_S5_4.bank",
  "special_03_s2": "Voice_Default_S5_4.bank",
  "special_03_s2-01": "Voice_Default_S5_4.bank",
  "special_03_s2-03": "Voice_Default_S5_4.bank",
  "special_03_s3_1": "Voice_Default_S5_4.bank",
  "special_03_s3_1-01": "Voice_Default_S5_4.bank",
  "special_03_s3_2": "Voice_Default_S5_4.bank",
  "special_04_s2_1": "Voice_Default_S5_4.bank",
  "special_04_s3_1": "Voice_Default_S5_4.bank",
  "special_04_s3_2-01": "Voice_Default_S5_4.bank",
  "special_04_s3_2-02": "Voice_Default_S5_4.bank",
  "special_04_s3_2-04": "Voice_Default_S5_4.bank",
  "special_04_s3_2-05": "Voice_Default_S5_4.bank",
  "special_04_s3_2-06": "Voice_Default_S5_4.bank",
  "special_04_s3_2-08": "Voice_Default_S5_4.bank",
  "special_05_s2": "Voice_Default_S5_4.bank",
  "special_05_s2-01": "Voice_Default_S5_4.bank",
  "special_05_s2-07": "Voice_Default_S5_4.bank",
  "special_05_s3": "Voice_Default_S5_4.bank",
  "special_05_s3-00": "Voice_Default_S5_4.bank",
  "special_05_s3-01": "Voice_Default_S5_4.bank",
  "special_05_s3-04": "Voice_Default_S5_4.bank",
  "special_05_s3-06": "Voice_Default_S5_4.bank",
  "special_06_s2_1": "Voice_Default_S5_4.bank",
  "special_06_s2_2": "Voice_Default_S5_4.bank",
  "special_06_s3_1-01": "Voice_Default_S5_4.bank",
  "special_06_s3_2": "Voice_Default_S5_4.bank",
  "special_06_s3_2-01": "Voice_Default_S5_4.bank",
  "special_06_s3_3": "Voice_Default_S5_4.bank",
  "special_07_s2_1-03": "Voice_Default_S5_4.bank",
  "special_07_s2_1-05": "Voice_Default_S5_4.bank",
  "special_07_s2_1-06": "Voice_Default_S5_4.bank",
  "special_07_s3_2": "Voice_Default_S5_4.bank",
  "special_07_s3_2-02": "Voice_Default_S5_4.bank",
  "special_07_s3_3": "Voice_Default_S5_4.bank",
  "special_07_s3_4": "Voice_Default_S5_4.bank",
  "special_08_s2-02": "Voice_Default_S5_4.bank",
  "special_08_s2-04": "Voice_Default_S5_4.bank",
  "special_08_s3_2": "Voice_Default_S5_4.bank",
  "special_08_s3_3": "Voice_Default_S5_4.bank",
  "special_09_s2_1": "Voice_Default_S5_4.bank",
  "special_09_s2_1-01": "Voice_Default_S5_4.bank",
  "special_09_s2_2": "Voice_Default_S5_4.bank",
  "special_09_s3_1": "Voice_Default_S5_4.bank",
  "special_09_s3_2": "Voice_Default_S5_4.bank",
  "special_09_s3_2-02": "Voice_Default_S5_4.bank",
  "special_09_s3_3": "Voice_Default_S5_4.bank",
  "special_09_s3_4-01": "Voice_Default_S5_4.bank",
  "special_10_s2_1-01": "Voice_Default_S5_4.bank",
  "special_10_s2_1-02": "Voice_Default_S5_4.bank",
  "special_10_s2_2": "Voice_Default_S5_4.bank",
  "special_10_s2_2-01": "Voice_Default_S5_4.bank",
  "special_10_s2_3": "Voice_Default_S5_4.bank",
  "special_10_s3-01": "Voice_Default_S5_4.bank",
  "special_11_s2_1-01": "Voice_Default_S5_4.bank",
  "special_11_s2_1-02": "Voice_Default_S5_4.bank",
  "special_11_s2_2": "Voice_Default_S5_4.bank",
  "special_11_s2_2-01": "Voice_Default_S5_4.bank",
  "special_11_s2_2-03": "Voice_Default_S5_4.bank",
  "special_11_s3_1": "Voice_Default_S5_4.bank",
  "special_11_s3_2": "Voice_Default_S5_4.bank",
  "special_11_s3_3": "Voice_Default_S5_4.bank",
  "special_12_s2": "Voice_Default_S5_4.bank",
  "special_12_s2-01": "Voice_Default_S5_4.bank",
  "special_12_s2-02": "Voice_Default_S5_4.bank",
  "special_12_s3_1": "Voice_Default_S5_4.bank",
  "special_12_s3_2": "Voice_Default_S5_4.bank",
  "special_12_s3_3": "Voice_Default_S5_4.bank",
  "special_vergil_s2-04": "Voice_Default_S5_4.bank",
  "special_vergil_s2-1_1-02": "Voice_Default_S5_4.bank",
  "special_vergil_s2-1_1-04": "Voice_Default_S5_4.bank",
  "special_vergil_s2-1_2-02": "Voice_Default_S5_4.bank",
  "special_vergil_s3": "Voice_Default_S5_4.bank",
  "special_vergil_s4-01": "Voice_Default_S5_4.bank"
 },
 "dll": "bc3859009f9f2f482719ed0606164500081d6d53d95b6043064c206423e25ef7",
 "events": {
  "story_10215_Faust_Ring_Disciple_CastOffAppearance": [
   [
    7,
    "battle_s2_10215_1_4-01"
   ],
   [
    7,
    "battle_s3_10215_1_3"
   ],
   [
    8,
    "battle_s2_10215_1_1"
   ],
   [
    8,
    "battle_s2_10215_1_4"
   ],
   [
    8,
    "battle_s2_10215_1_4-02"
   ],
   [
    8,
    "battle_s3_10215_1_2-02"
   ],
   [
    9,
    "battle_s3_10215_1_1"
   ],
   [
    9,
    "battle_s3_10215_1_3-01"
   ],
   [
    10,
    "battle_special_10215_2"
   ],
   [
    17,
    "battle_s2_10215_1_3-02"
   ],
   [
    17,
    "battle_s3_10215_1_3"
   ],
   [
    37,
    "battle_s2_10215_1_6-02"
   ]
  ],
  "story_10314_Donquixote_Index_Disciple_AwakenAppearance": [
   [
    7,
    "battle_s3_10314_1_1-01"
   ],
   [
    7,
    "battle_s3_10314_1_2"
   ],
   [
    8,
    "battle_s3_10314_1_2-03"
   ],
   [
    8,
    "battle_s3_10314_1_3-03"
   ],
   [
    9,
    "battle_s3_10314_1_1-01"
   ],
   [
    9,
    "battle_s3_10314_1_2-01"
   ],
   [
    9,
    "battle_s3_10314_1_3"
   ],
   [
    9,
    "battle_s3_10314_1_4"
   ],
   [
    9,
    "battle_s3_10314_1_4-01"
   ],
   [
    10,
    "battle_s3_10314_1_1-02"
   ],
   [
    10,
    "battle_s3_10314_1_4-02"
   ],
   [
    17,
    "battle_s3_10314_1_1-02"
   ],
   [
    17,
    "battle_s3_10314_1_3-01"
   ],
   [
    17,
    "battle_s3_10314_1_3-02"
   ],
   [
    37,
    "battle_s3_10314_1_2-02"
   ]
  ],
  "story_10401_Ryoshu_Base_CP9Appearance": [
   [
    8,
    "battle_s2_10401_1_1"
   ],
   [
    8,
    "battle_s2_10401_1_2"
   ],
   [
    9,
    "battle_s3_10401_1_1"
   ],
   [
    9,
    "battle_s3_10401_1_2"
   ]
  ],
  "story_10701_Heathclif_Base_C6Appearance": [
   [
    8,
    "battle_s2_10702_1_1"
   ],
   [
    8,
    "battle_s3_10701_1_2"
   ],
   [
    9,
    "battle_s3_10701_1_3"
   ],
   [
    9,
    "battle_s3_10701_1_4"
   ],
   [
    9,
    "battle_s3_10701_1_6"
   ]
  ],
  "story_10710_Heathclif_WHunt_RideAppearance": [
   [
    7,
    "battle_s2_10710_1_1"
   ],
   [
    7,
    "battle_s2_10710_1_2"
   ],
   [
    8,
    "battle_s2_10710_ride_1"
   ],
   [
    8,
    "battle_s3_10710_1_1"
   ],
   [
    9,
    "battle_s3_10710_ride_4"
   ],
   [
    9,
    "battle_s4_8173_1"
   ],
   [
    10,
    "battle_s3_10710_large_2"
   ],
   [
    10,
    "battle_s3_10710_large_3"
   ],
   [
    17,
    "battle_s2_10710_1_1-01"
   ],
   [
    17,
    "battle_s2_10710_1_2-01"
   ],
   [
    17,
    "battle_s3_10710_1_1-01"
   ],
   [
    37,
    "battle_s0_10710_4"
   ],
   [
    37,
    "battle_s2_8173_3-09"
   ]
  ],
  "story_1079": [
   [
    7,
    "7SV-BV-013-1_1"
   ],
   [
    7,
    "7SV-BV-013-1_1-01"
   ],
   [
    8,
    "7SV-055-03"
   ],
   [
    9,
    "7SV-BV-013-3-02"
   ],
   [
    10,
    "7SV-BV-014-1_3"
   ],
   [
    10,
    "7SV-BV-014-1_4"
   ],
   [
    10,
    "7SV-BV-014-1_5"
   ],
   [
    11,
    "7SV-055-03"
   ],
   [
    12,
    "7SV-BV-016"
   ],
   [
    13,
    "7SV-BV-017"
   ],
   [
    14,
    "7SV-BV-018-1_2-02"
   ],
   [
    14,
    "7SV-BV-018-1_3"
   ],
   [
    15,
    "7SV-BV-019-1_1-01"
   ],
   [
    15,
    "7SV-BV-019-1_2"
   ],
   [
    15,
    "7SV-BV-019-1_3"
   ],
   [
    16,
    "7SV-BV-019-1_2"
   ],
   [
    16,
    "7SV-BV-020-1_2"
   ],
   [
    16,
    "7SV-BV-020-1_3"
   ],
   [
    24,
    "7SV-BV-021_1"
   ],
   [
    24,
    "7SV-BV-021_2"
   ],
   [
    37,
    "7SV-050-05"
   ],
   [
    37,
    "7SV-051-03-03"
   ],
   [
    37,
    "7SV-053-06-03"
   ],
   [
    37,
    "7SV-054-03-02"
   ],
   [
    37,
    "7SV-055-01-01"
   ]
  ],
  "story_10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance": [
   [
    7,
    "battle_s2_10915_1_1-04"
   ],
   [
    7,
    "battle_s2_10915_1_2-05"
   ],
   [
    8,
    "battle_s2_10915_1_1-06"
   ],
   [
    8,
    "battle_s2_10915_1_2-03"
   ],
   [
    9,
    "battle_s2_10915_1_2-06"
   ],
   [
    9,
    "battle_s3_10915_1_1"
   ],
   [
    9,
    "battle_s3_10915_1_2"
   ],
   [
    9,
    "battle_s3_10915_1_5"
   ],
   [
    11,
    "battle_s3_10915_1_3-01"
   ],
   [
    11,
    "battle_s3_10915_1_4-03"
   ],
   [
    12,
    "battle_s3_10915_1_4-02"
   ],
   [
    12,
    "battle_special_10915_1_1"
   ],
   [
    12,
    "battle_special_10915_1_2"
   ],
   [
    12,
    "battle_special_10915_1_3"
   ],
   [
    17,
    "battle_s2_10915_1_2-01"
   ],
   [
    17,
    "battle_s3_10915_1_2-03"
   ],
   [
    17,
    "battle_s3_10915_1_3-03"
   ],
   [
    37,
    "battle_s2_10915_1_2-04"
   ]
  ],
  "story_11009_Sinclair_Philip_AwakenAppearance": [
   [
    7,
    "battle_s2_11009_2_2-02"
   ],
   [
    8,
    "battle_s2_11009_2_2"
   ],
   [
    8,
    "battle_s2_11009_2_3"
   ],
   [
    8,
    "battle_s2_11009_2_3-03"
   ],
   [
    8,
    "battle_s2_11009_2_4"
   ],
   [
    9,
    "battle_s3_11009_2_1"
   ],
   [
    17,
    "battle_s2_11009_2_1-02"
   ],
   [
    17,
    "battle_s2_11009_2_3-01"
   ]
  ],
  "story_11016_Sinclair_Buffet_PerfectAppearance": [
   [
    7,
    "battle_s1_11016_2_1-03"
   ],
   [
    7,
    "battle_s1_11016_2_2-01"
   ],
   [
    7,
    "battle_s1_11016_2_3-04"
   ],
   [
    8,
    "battle_s1_11016_2_3"
   ],
   [
    8,
    "battle_s2_11016_2_2"
   ],
   [
    8,
    "battle_s2_11016_2_4"
   ],
   [
    9,
    "battle_s3_11016_2_1"
   ],
   [
    9,
    "battle_s3_11016_2_1-01"
   ],
   [
    9,
    "battle_s3_11016_2_2"
   ],
   [
    9,
    "battle_s3_11016_2_3"
   ],
   [
    10,
    "battle_s2_11016_2_3"
   ],
   [
    10,
    "battle_special_11016_9_a"
   ],
   [
    10,
    "battle_special_11016_9_b_1"
   ],
   [
    11,
    "battle_special_11016_10_a"
   ],
   [
    11,
    "battle_special_11016_10_b"
   ],
   [
    12,
    "battle_s1_11016_2_1-02"
   ],
   [
    12,
    "battle_s2_11016_2_3"
   ],
   [
    13,
    "battle_s3_11016_2_1-01"
   ],
   [
    13,
    "battle_s3_11016_2_2-01"
   ],
   [
    13,
    "battle_s3_11016_2_3-01"
   ],
   [
    14,
    "battle_special_11016_10_a"
   ],
   [
    14,
    "battle_special_11016_10_b"
   ],
   [
    16,
    "battle_s1_11016_2_3-01"
   ],
   [
    17,
    "battle_s1_11016_2_2-02"
   ],
   [
    17,
    "battle_s1_11016_2_2-03"
   ],
   [
    17,
    "battle_s1_11016_2_2-04"
   ],
   [
    17,
    "battle_s1_11016_2_2-05"
   ],
   [
    37,
    "battle_s1_11016_2_1-01"
   ],
   [
    37,
    "battle_s1_11016_2_1-05"
   ]
  ],
  "story_1126_BlackHand_Mao_JaroAppearance": [
   [
    7,
    "8SV-BR-B-002-01"
   ],
   [
    8,
    "8SV-BR-B-002-03"
   ],
   [
    9,
    "8SV-BR-B-001-01"
   ],
   [
    10,
    "8SV-BR-B-002-01"
   ],
   [
    10,
    "8SV-BR-B-003"
   ],
   [
    11,
    "8SV-BR-B-002-01"
   ],
   [
    11,
    "8SV-BR-B-003-01"
   ],
   [
    17,
    "8SV-BR-B-002"
   ]
  ],
  "story_1133_BlackHand_Mao_JaroAppearance": [
   [
    7,
    "8SV-BR-B-002-01"
   ],
   [
    8,
    "8SV-BR-B-002-03"
   ],
   [
    9,
    "8SV-BR-B-001-01"
   ],
   [
    10,
    "8SV-BR-B-002-01"
   ],
   [
    10,
    "8SV-BR-B-003"
   ],
   [
    11,
    "8SV-BR-B-002-01"
   ],
   [
    11,
    "8SV-BR-B-003-01"
   ],
   [
    12,
    "8SV-BR-B-002-01"
   ],
   [
    12,
    "8SV-BR-B-002-03"
   ],
   [
    12,
    "8SV-BR-B-003-01"
   ],
   [
    17,
    "8SV-BR-B-002"
   ]
  ],
  "story_1135_NLONL_ContemptSpiral_JiahuanAppearance": [
   [
    7,
    "8SV-BR-D-001"
   ],
   [
    7,
    "8SV-BR-D-002-01"
   ],
   [
    8,
    "8SV-BR-D-002"
   ],
   [
    8,
    "8SV-BR-D-003-01"
   ],
   [
    9,
    "8SV-BR-D-001-01"
   ],
   [
    9,
    "8SV-BR-D-003"
   ],
   [
    9,
    "8SV-BR-D-003-01"
   ],
   [
    10,
    "8SV-BR-D-001-01"
   ],
   [
    11,
    "8SV-BR-D-002-01"
   ],
   [
    11,
    "8SV-BR-D-003-01"
   ],
   [
    12,
    "8SV-BR-D-001-01"
   ],
   [
    12,
    "8SV-BR-D-002-01"
   ],
   [
    13,
    "8SV-037"
   ],
   [
    17,
    "8SV-BR-D-001"
   ],
   [
    17,
    "8SV-BR-D-003-01"
   ]
  ],
  "story_1136_NLONL_DerSchutze_GuboAppearance": [
   [
    7,
    "8SV-BR-E-002-04"
   ],
   [
    8,
    "8SV-BR-E-002-02"
   ],
   [
    9,
    "8SV-BR-E-002-04"
   ],
   [
    9,
    "8SV-BR-E-002-05"
   ],
   [
    10,
    "8SV-BR-E-001-01"
   ],
   [
    10,
    "8SV-BR-E-002-05"
   ],
   [
    10,
    "8SV-BR-E-003-05"
   ],
   [
    11,
    "8SV-BR-E-002-04"
   ],
   [
    11,
    "8SV-BR-E-002-05"
   ],
   [
    12,
    "8SV-BR-E-002-04"
   ],
   [
    12,
    "8SV-BR-E-002-05"
   ],
   [
    13,
    "8SV-BR-E-001"
   ],
   [
    13,
    "8SV-BR-E-002-05"
   ],
   [
    14,
    "8SV-BR-E-002-01"
   ],
   [
    14,
    "8SV-BR-E-002-02"
   ],
   [
    14,
    "8SV-BR-E-002-05"
   ],
   [
    17,
    "8SV-BR-E-002-02"
   ],
   [
    17,
    "8SV-BR-E-002-04"
   ]
  ],
  "story_1137_JiaqiuAppearance": [
   [
    7,
    "8SV-BR-A-001"
   ],
   [
    7,
    "8SV-BR-A-001-02"
   ],
   [
    8,
    "8SV-BR-A-001-02"
   ],
   [
    8,
    "8SV-BR-A-001-08"
   ],
   [
    9,
    "8SV-BR-A-001-12"
   ],
   [
    9,
    "8SV-BR-A-002-07"
   ],
   [
    9,
    "8SV-BR-A-002-08"
   ],
   [
    10,
    "8SV-BR-A-002-07"
   ],
   [
    11,
    "8SV-023"
   ],
   [
    12,
    "8SV-023"
   ],
   [
    13,
    "8SV-BR-A-001-04"
   ],
   [
    13,
    "8SV-BR-A-001-08"
   ],
   [
    13,
    "8SV-BR-A-001-10"
   ],
   [
    13,
    "8SV-BR-A-002-06"
   ],
   [
    13,
    "8SV-BR-A-002-10"
   ],
   [
    14,
    "8SV-024"
   ],
   [
    15,
    "8SV-020"
   ],
   [
    16,
    "8SV-BR-A-002-10"
   ],
   [
    17,
    "8SV-BR-A-001"
   ],
   [
    17,
    "8SV-BR-A-001-09"
   ],
   [
    37,
    "8SV-BR-A-002-04"
   ],
   [
    37,
    "8SV-BR-A-002-11"
   ]
  ],
  "story_1145_Thumb_LeiHengAppearance": [
   [
    7,
    "8SV-BR-C-001"
   ],
   [
    7,
    "8SV-BR-C-001-02"
   ],
   [
    8,
    "8SV-BR-C-001-01"
   ],
   [
    8,
    "8SV-BR-C-002-02"
   ],
   [
    8,
    "8SV-BR-C-003-01"
   ],
   [
    9,
    "8SV-027"
   ],
   [
    9,
    "8SV-BR-C-001"
   ],
   [
    11,
    "8SV-031"
   ],
   [
    11,
    "8SV-BR-C-003"
   ],
   [
    13,
    "8SV-BR-C-001"
   ],
   [
    13,
    "8SV-BR-C-001-02"
   ],
   [
    17,
    "8SV-BR-C-001"
   ],
   [
    17,
    "8SV-BR-C-001-02"
   ],
   [
    17,
    "8SV-BR-C-002-01"
   ]
  ],
  "story_1146_Elder_1Appearance": [
   [
    7,
    "8SV-BR-GA-001"
   ],
   [
    7,
    "8SV-BR-GA-003"
   ],
   [
    8,
    "8SV-BR-GA-003"
   ],
   [
    9,
    "8SV-BR-GA-002"
   ],
   [
    10,
    "8SV-BR-GA-004"
   ],
   [
    10,
    "8SV-BR-GA-005"
   ],
   [
    11,
    "8SV-BR-GA-002"
   ],
   [
    11,
    "8SV-BR-GA-006"
   ],
   [
    12,
    "8SV-BR-GA-001"
   ],
   [
    17,
    "8SV-BR-G-008"
   ],
   [
    17,
    "8SV-BR-GA-002"
   ],
   [
    17,
    "8SV-BR-GA-003"
   ]
  ],
  "story_1152_Elder_2Appearance": [
   [
    7,
    "8SV-051"
   ],
   [
    7,
    "8SV-052"
   ],
   [
    8,
    "8SV-BR-G-005"
   ],
   [
    9,
    "8SV-BR-G-008"
   ],
   [
    9,
    "8SV-BR-G-010"
   ],
   [
    10,
    "8SV-BR-G-009"
   ],
   [
    11,
    "8SV-061"
   ],
   [
    11,
    "8SV-BR-G-002"
   ],
   [
    13,
    "8SV-BR-G-004"
   ],
   [
    13,
    "8SV-BR-G-007"
   ],
   [
    14,
    "8SV-BR-G-003"
   ],
   [
    14,
    "8SV-BR-G-009"
   ],
   [
    15,
    "8SV-BR-G-012"
   ],
   [
    16,
    "8SV-BR-G-011"
   ],
   [
    17,
    "8SV-BR-G-001"
   ],
   [
    17,
    "8SV-BR-G-003"
   ],
   [
    24,
    "8SV-057"
   ],
   [
    25,
    "8SV-BR-G-005"
   ],
   [
    26,
    "8SV-058"
   ]
  ],
  "story_1247_Wei_BerserkAppearance": [
   [
    7,
    "85SV-077_1_1"
   ],
   [
    7,
    "85SV-077_1_2"
   ],
   [
    8,
    "85SV-077_2_2-01"
   ],
   [
    8,
    "85SV-077_2_3"
   ],
   [
    8,
    "85SV-077_2_4"
   ],
   [
    8,
    "85SV-077_2_5"
   ],
   [
    9,
    "85SV-077_3-02"
   ],
   [
    10,
    "85SV-077_3-02"
   ],
   [
    10,
    "85SV-078"
   ],
   [
    11,
    "85SV-079"
   ],
   [
    12,
    "85SV-080"
   ],
   [
    13,
    "85SV-077_3"
   ],
   [
    13,
    "85SV-077_3-01"
   ],
   [
    13,
    "85SV-081"
   ],
   [
    14,
    "85SV-082"
   ],
   [
    17,
    "85SV-077_1_1"
   ],
   [
    17,
    "85SV-077_1_1-01"
   ],
   [
    17,
    "85SV-077_1_1-02"
   ],
   [
    37,
    "85SV-077_1_1-02"
   ],
   [
    37,
    "85SV-077_2_4"
   ],
   [
    37,
    "85SV-077_3"
   ]
  ],
  "story_1286_SFamily_Mob_Named_UpgradeAppearance": [
   [
    7,
    "85SV-090_1_1"
   ],
   [
    7,
    "85SV-090_1_2"
   ],
   [
    8,
    "85SV-090_2_1"
   ],
   [
    8,
    "85SV-090_2_2"
   ],
   [
    9,
    "85SV-090_3_1"
   ],
   [
    9,
    "85SV-090_3_2"
   ],
   [
    9,
    "85SV-090_3_3"
   ],
   [
    9,
    "85SV-090_3_4"
   ],
   [
    10,
    "85SV-090_1_2"
   ],
   [
    10,
    "85SV-091"
   ],
   [
    11,
    "85SV-090_7_1"
   ],
   [
    13,
    "85SV-094_1"
   ],
   [
    13,
    "85SV-094_2"
   ],
   [
    13,
    "85SV-094_3"
   ],
   [
    13,
    "85SV-094_4"
   ],
   [
    14,
    "85SV-093_1"
   ],
   [
    14,
    "85SV-093_2"
   ],
   [
    14,
    "85SV-093_3"
   ],
   [
    14,
    "85SV-093_4"
   ],
   [
    17,
    "85SV-090_1_1-03"
   ],
   [
    17,
    "85SV-090_2_1-03"
   ],
   [
    17,
    "85SV-090_2_2-03"
   ]
  ],
  "story_1306_Thumb_DiscipleAppearance": [
   [
    7,
    "9SV-BAT7-BR1-1-01"
   ],
   [
    7,
    "9SV-BAT7-BR1-2"
   ],
   [
    8,
    "9SV-BAT7-01-2-02"
   ],
   [
    8,
    "9SV-BAT7-BR2-3-03"
   ],
   [
    9,
    "9SV-BAT7-BR3-1-02"
   ],
   [
    9,
    "9SV-BAT7-BR3-2-02"
   ],
   [
    9,
    "9SV-BAT7-BR3-3-01"
   ],
   [
    9,
    "9SV-BAT7-BR3-3-02"
   ],
   [
    10,
    "9SV-BAT7-00-01"
   ],
   [
    10,
    "9SV-BAT7-00-05"
   ],
   [
    11,
    "9SV-BAT7-01-5-01"
   ],
   [
    11,
    "9SV-BAT7-BR1-2-04"
   ],
   [
    17,
    "9SV-BAT7-BR1-1-04"
   ],
   [
    17,
    "9SV-BAT7-BR2-2-02"
   ],
   [
    17,
    "9SV-BAT7-BR2-3"
   ],
   [
    37,
    "9SV-BAT7-BR2-3"
   ],
   [
    37,
    "9SV-BAT7-BR3-2-02"
   ]
  ],
  "story_1314_Thumb_FatherAppearance": [
   [
    7,
    "9SV-BAT8-BR1-1"
   ],
   [
    8,
    "9SV-BAT8-BR1-1-02"
   ],
   [
    8,
    "9SV-BAT8-BR1-1-04"
   ],
   [
    9,
    "9SV-BAT8-BR3-1-01"
   ],
   [
    9,
    "9SV-BAT8-BR3-2-04"
   ],
   [
    10,
    "9SV-BAT8-BR3-1-05"
   ],
   [
    10,
    "9SV-BAT8-BR3-2-01"
   ],
   [
    10,
    "9SV-BAT8-BR4-1-01"
   ],
   [
    11,
    "9SV-BAT8-BR3-2-09"
   ],
   [
    11,
    "9SV-BAT8-BR3-2-10"
   ],
   [
    11,
    "9SV-BAT8-BR5-2-01"
   ],
   [
    12,
    "9SV-BAT8-06-1"
   ],
   [
    12,
    "9SV-BAT8-06-3"
   ],
   [
    12,
    "9SV-BAT8-06-4-01"
   ],
   [
    12,
    "9SV-BAT8-BR3-1-06"
   ],
   [
    13,
    "9SV-BAT8-07-1"
   ],
   [
    17,
    "9SV-BAT8-BR1-1-04"
   ],
   [
    17,
    "9SV-BAT8-BR1-1-06"
   ],
   [
    17,
    "9SV-BAT8-BR3-1"
   ],
   [
    17,
    "9SV-BAT8-BR3-1-02"
   ],
   [
    17,
    "9SV-BAT8-BR3-2-07"
   ],
   [
    37,
    "9SV-BAT8-BR2-1-02"
   ]
  ],
  "story_1318_Pinky_DiscipleAppearance": [
   [
    8,
    "9SV-BAT4-BR_2"
   ],
   [
    9,
    "9SV-BAT4-BR_1-01"
   ],
   [
    9,
    "9SV-BAT4-BR_3-02"
   ],
   [
    10,
    "9SV-BAT4-BR_2-02"
   ],
   [
    10,
    "9SV-BAT4-BR_2-03"
   ],
   [
    11,
    "9SV-BAT4-BR_1-03"
   ],
   [
    13,
    "9SV-BAT4-BR_3-01"
   ],
   [
    15,
    "9SV-BAT4-BR_2-04"
   ],
   [
    15,
    "9SV-BAT4-BR_3-04"
   ],
   [
    16,
    "9SV-BAT4-BR_1-02"
   ],
   [
    16,
    "9SV-BAT4-BR_2-05"
   ],
   [
    16,
    "9SV-BAT4-BR_3-01"
   ],
   [
    17,
    "9SV-BAT4-BR_2"
   ],
   [
    17,
    "9SV-BAT4-BR_2-04"
   ],
   [
    17,
    "9SV-BAT4-BR_3-04"
   ],
   [
    37,
    "9SV-BAT4-BR_2"
   ]
  ],
  "story_1319_RingFinger_DiscipleAppearance": [
   [
    7,
    "9SV-BAT16-05-1"
   ],
   [
    7,
    "9SV-BAT16-05-2"
   ],
   [
    7,
    "9SV-BAT16-BR1-01"
   ],
   [
    7,
    "9SV-BAT16-BR1-05"
   ],
   [
    8,
    "9SV-BAT16-BR2-1-01"
   ],
   [
    8,
    "9SV-BAT16-BR2-2-02"
   ],
   [
    9,
    "9SV-BAT16-BR1-04"
   ],
   [
    9,
    "9SV-BAT16-BR1-05"
   ],
   [
    9,
    "9SV-BAT16-BR2-2-03"
   ],
   [
    9,
    "9SV-BAT16-BR3-1-04"
   ],
   [
    10,
    "9SV-BAT16-05-2"
   ],
   [
    10,
    "9SV-BAT16-05-4-01"
   ],
   [
    11,
    "9SV-BAT16-06-1"
   ],
   [
    11,
    "9SV-BAT16-06-2"
   ],
   [
    11,
    "9SV-BAT16-06-6-01"
   ],
   [
    17,
    "9SV-BAT16-BR2-2-02"
   ],
   [
    17,
    "9SV-BAT16-BR3-3-02"
   ],
   [
    37,
    "9SV-BAT16-05-3-01"
   ],
   [
    37,
    "9SV-BAT16-05-5-01"
   ]
  ],
  "story_1322_Pinky_Father2pAppearance": [
   [
    7,
    "9SV-BAT14-BR1-1"
   ],
   [
    8,
    "9SV-BAT14-BR1-1-02"
   ],
   [
    8,
    "9SV-BAT14-BR2-1-01"
   ],
   [
    9,
    "9SV-BAT14-BR3-2"
   ],
   [
    10,
    "9SV-BAT14-BR2-2-01"
   ],
   [
    11,
    "9SV-BAT14-BR2-1"
   ],
   [
    12,
    "9SV-BAT14-BR2-1-03"
   ],
   [
    13,
    "9SV-BAT14-BR1-1-02"
   ],
   [
    37,
    "9SV-BAT14-BR1-1-02"
   ]
  ],
  "story_1322_Pinky_FatherAppearance": [
   [
    7,
    "9SV-BAT14-BR1-1"
   ],
   [
    8,
    "9SV-BAT14-BR1-1-02"
   ],
   [
    8,
    "9SV-BAT14-BR2-1-01"
   ],
   [
    9,
    "9SV-BAT14-BR3-2"
   ],
   [
    10,
    "9SV-BAT14-BR2-2-01"
   ],
   [
    11,
    "9SV-BAT14-BR2-1"
   ],
   [
    12,
    "9SV-BAT14-BR2-1-03"
   ],
   [
    13,
    "9SV-BAT14-BR1-1-02"
   ],
   [
    15,
    "9SV-BAT14-BR1-1-03"
   ],
   [
    16,
    "9SV-BAT14-03"
   ],
   [
    16,
    "9SV-BAT14-03-1"
   ],
   [
    16,
    "9SV-BAT14-03-2"
   ],
   [
    16,
    "9SV-BAT14-03-3"
   ]
  ],
  "story_1325_Index_Disciple_NormalAppearance": [
   [
    7,
    "9SV-BAT18-BR2-1-02"
   ],
   [
    7,
    "9SV-BAT18-BR2-2"
   ],
   [
    8,
    "9SV-BAT18-BR2-1"
   ],
   [
    8,
    "9SV-BAT18-BR2-1-01"
   ],
   [
    8,
    "9SV-BAT18-BR2-3"
   ],
   [
    9,
    "9SV-BAT18-BR1-1-03"
   ],
   [
    9,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    9,
    "9SV-BAT18-BR3-3-01"
   ],
   [
    10,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR2-1-03"
   ],
   [
    10,
    "9SV-BAT18-BR2-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    10,
    "9SV-BAT18-BR3-3-01"
   ],
   [
    17,
    "9SV-BAT18-BR2-1-02"
   ],
   [
    17,
    "9SV-BAT18-BR2-2"
   ]
  ],
  "story_1325_Index_discipleAppearance": [
   [
    7,
    "9SV-BAT18-BR1-1"
   ],
   [
    7,
    "9SV-BAT18-BR1-1-03"
   ],
   [
    8,
    "9SV-BAT18-BR3-3"
   ],
   [
    9,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    9,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    9,
    "9SV-BAT18-BR3-2"
   ],
   [
    10,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR3-1-01"
   ],
   [
    11,
    "9SV-BAT18-BR1-1-02"
   ],
   [
    11,
    "9SV-BAT18-BR3-2"
   ],
   [
    12,
    "9SV-BAT18-BR1-1-02"
   ],
   [
    12,
    "9SV-BAT18-BR3-2"
   ]
  ],
  "story_1327_MiddleFinger_fatherAppearance": [
   [
    7,
    "9SV-BAT3-BR1-1"
   ],
   [
    7,
    "9SV-BAT3-BR1-2"
   ],
   [
    8,
    "9SV-BAT3-BR2-1"
   ],
   [
    8,
    "9SV-BAT3-BR2-2"
   ],
   [
    9,
    "9SV-BAT3-BR1-1-06"
   ],
   [
    9,
    "9SV-BAT3-BR2-2-02"
   ],
   [
    9,
    "9SV-BAT3-BR2-2-04"
   ],
   [
    10,
    "9SV-BAT3-BR4-1"
   ],
   [
    10,
    "9SV-BAT3-BR4-2-02"
   ],
   [
    10,
    "9SV-BAT3-BR4-3"
   ],
   [
    11,
    "9SV-BAT3-BR4-2-01"
   ],
   [
    11,
    "9SV-BAT3-BR5-1"
   ],
   [
    12,
    "9SV-BAT3-06_1"
   ],
   [12, "9SV-BAT3-06_2"],
   [12, "9SV-BAT3-06_2-01"],
   [12, "9SV-BAT3-06_3"],
   [
    12,
    "9SV-BAT3-BR1-2-01"
   ],
   [
    12,
    "9SV-BAT3-BR2-1"
   ],
   [
    12,
    "9SV-BAT3-BR2-2-04"
   ],
   [
    17,
    "9SV-BAT3-BR1-2"
   ],
   [
    17,
    "9SV-BAT3-BR2-1"
   ],
   [
    17,
    "9SV-BAT3-BR2-2-02"
   ]
  ],
  "story_1327_MiddleFinger_father_Phase4Appearance": [
   [
    7,
    "9SV-BAT3-BR6-1"
   ],
   [
    7,
    "9SV-BAT3-BR6-2-01"
   ],
   [
    8,
    "9SV-BAT3-BR7-1"
   ],
   [
    8,
    "9SV-BAT3-BR7-2"
   ],
   [
    8,
    "9SV-BAT3-BR7-3"
   ],
   [
    9,
    "9SV-BAT3-BR1-2-06"
   ],
   [
    9,
    "9SV-BAT3-BR4-3-02"
   ],
   [
    9,
    "9SV-BAT3-BR6-2-02"
   ],
   [
    9,
    "9SV-BAT3-BR8-1"
   ],
   [
    9,
    "9SV-BAT3-BR8-2"
   ],
   [
    9,
    "9SV-BAT3-BR8-3-01"
   ],
   [
    9,
    "9SV-BAT3-BR8-4"
   ],
   [
    10,
    "9SV-BAT3-BR9-1-02"
   ],
   [
    11,
    "9SV-BAT3-BR4-3-02"
   ],
   [
    11,
    "9SV-BAT3-BR6-2-02"
   ],
   [
    11,
    "9SV-BAT3-BR8-4"
   ],
   [
    12,
    "9SV-BAT3-BR1-2-06"
   ],
   [
    12,
    "9SV-BAT3-BR8-1"
   ],
   [
    12,
    "9SV-BAT3-BR8-2"
   ],
   [
    12,
    "9SV-BAT3-BR8-3-01"
   ],
   [
    17,
    "9SV-BAT3-BR4-2"
   ],
   [
    17,
    "9SV-BAT3-BR4-3-01"
   ],
   [
    17,
    "9SV-BAT3-BR6-1-01"
   ],
   [
    17,
    "9SV-BAT3-BR6-2-01"
   ],
   [
    37,
    "9SV-BAT3-BR4-1-01"
   ]
  ],
  "story_1328_MiddleFinger_discipleAppearance": [
   [
    7,
    "9SV-BAT13-BR1-1"
   ],
   [
    7,
    "9SV-BAT13-BR2-1"
   ],
   [
    8,
    "9SV-BAT13-BR1-2"
   ],
   [
    8,
    "9SV-BAT13-BR2-1"
   ],
   [
    9,
    "9SV-BAT13-BR2-1-01"
   ],
   [
    10,
    "9SV-BAT13-BR1-2-02"
   ],
   [
    10,
    "9SV-BAT13-BR3-1"
   ],
   [
    10,
    "9SV-BAT13-BR3-2-01"
   ],
   [
    11,
    "9SV-BAT13-03-01"
   ],
   [
    11,
    "9SV-BAT13-BR1-1-01"
   ],
   [
    12,
    "9SV-BAT13-BR3-1-02"
   ]
  ],
  "story_1331_RingFinger_FatherAppearance": [
   [
    7,
    "9SV-BAT15-01"
   ],
   [
    8,
    "9SV-BAT15-BR1-1"
   ],
   [
    8,
    "9SV-BAT15-BR1-3"
   ],
   [
    9,
    "9SV-BAT15-BR1-2"
   ],
   [
    9,
    "9SV-BAT15-BR2-1-02"
   ],
   [
    9,
    "9SV-BAT15-BR2-1-03"
   ],
   [
    9,
    "9SV-BAT15-BR2-2"
   ],
   [
    10,
    "9SV-BAT15-04-01"
   ],
   [
    13,
    "9SV-BAT15-BR3-1-02"
   ],
   [
    13,
    "9SV-BAT15-BR3-4-01"
   ],
   [
    14,
    "9SV-BAT15-07"
   ],
   [
    15,
    "9SV-BAT15-11-01"
   ]
  ],
  "story_1336_RingFinger_Disciple_CastoffAppearance": [
   [
    7,
    "9SV-BAT16-BR4-2"
   ],
   [
    7,
    "9SV-BAT16-BR4-3"
   ],
   [
    8,
    "9SV-BAT16-BR4-2"
   ],
   [
    8,
    "9SV-BAT16-BR5-1-01"
   ],
   [
    8,
    "9SV-BAT16-BR5-2"
   ],
   [
    9,
    "9SV-BAT16-BR6-2-05"
   ],
   [
    9,
    "9SV-BAT16-BR6-3-01"
   ],
   [
    9,
    "9SV-BAT16-BR6-3-05"
   ],
   [
    10,
    "9SV-BAT16-13-1"
   ],
   [
    10,
    "9SV-BAT16-13-4-01"
   ],
   [
    10,
    "9SV-BAT16-BR5-1"
   ],
   [
    11,
    "9SV-BAT16-14-1"
   ],
   [
    12,
    "9SV-BAT16-BR7-1"
   ],
   [
    12,
    "9SV-BAT16-BR7-2"
   ],
   [
    17,
    "9SV-BAT16-BR4-3"
   ],
   [
    17,
    "9SV-BAT16-BR6-3-01"
   ],
   [
    37,
    "9SV-BAT16-BR6-3-03"
   ],
   [
    37,
    "9SV-BAT16-BR6-3-05"
   ]
  ],
  "story_1339": [
   [
    7,
    "9SV-BAT9-01"
   ],
   [
    8,
    "9SV-BAT9-02"
   ],
   [
    9,
    "9SV-BAT9-03"
   ],
   [
    10,
    "9SV-BAT9-04"
   ],
   [
    11,
    "9SV-BAT9-05"
   ],
   [
    12,
    "9SV-BAT9-06"
   ],
   [
    13,
    "9SV-BAT9-07"
   ],
   [
    14,
    "9SV-BAT9-08"
   ],
   [
    15,
    "9SV-BAT9-09"
   ]
  ],
  "story_1343": [
   [
    7,
    "9SV-BAT99-02-07"
   ],
   [
    8,
    "9SV-BAT99-02-06"
   ],
   [
    9,
    "9SV-BAT99-02-02"
   ],
   [
    10,
    "9SV-BAT99-02"
   ],
   [
    10,
    "9SV-BAT99-02-07"
   ],
   [
    11,
    "9SV-BAT99-02-01"
   ],
   [
    11,
    "9SV-BAT99-02-02"
   ],
   [
    11,
    "9SV-BAT99-02-07"
   ],
   [
    12,
    "9SV-BAT99-02-03"
   ],
   [
    17,
    "9SV-BAT99-02-05"
   ],
   [
    17,
    "9SV-BAT99-02-07"
   ]
  ],
  "story_1347_Index_fatherAppearance": [
   [
    7,
    "9SV-BAT17-BR1-1-01"
   ],
   [
    7,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    7,
    "9SV-BAT17-BR1-1-04"
   ],
   [
    8,
    "9SV-BAT17-BR1-2-01"
   ],
   [
    8,
    "9SV-BAT17-BR1-2-02"
   ],
   [
    8,
    "9SV-BAT17-BR1-2-03"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-02"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-03"
   ],
   [
    9,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT17-BR4-2"
   ],
   [
    10,
    "9SV-BAT17-BR4-2-03"
   ],
   [
    10,
    "9SV-BAT17-BR5-2-01"
   ],
   [
    11,
    "9SV-BAT17-BR1-1"
   ],
   [
    11,
    "9SV-BAT17-BR1-1-01"
   ],
   [
    11,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    12,
    "9SV-BAT17-BR2-1"
   ],
   [
    12,
    "9SV-BAT17-BR2-1-01"
   ],
   [
    12,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    13,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    13,
    "9SV-BAT17-BR2-4-01"
   ],
   [
    13,
    "9SV-BAT17-BR3-1-06"
   ],
   [
    14,
    "9SV-BAT17-BR1-2-01"
   ],
   [
    14,
    "9SV-BAT17-BR1-2-04"
   ],
   [
    14,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-02"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-03"
   ],
   [
    15,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    16,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    16,
    "9SV-BAT17-BR3-2-08"
   ],
   [
    16,
    "9SV-BAT17-BR4-2"
   ],
   [
    16,
    "9SV-BAT17-BR4-2-03"
   ],
   [
    20,
    "9SV-BAT17-BR1-2-03"
   ],
   [
    20,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    20,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    21,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    21,
    "9SV-BAT17-BR1-1-04"
   ],
   [
    21,
    "9SV-BAT17-BR2-1-01"
   ],
   [
    21,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    21,
    "9SV-BAT17-BR5-2-01"
   ],
   [
    32,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    32,
    "9SV-BAT17-BR2-1"
   ],
   [
    33,
    "9SV-BAT17-BR1-2-02"
   ],
   [
    33,
    "9SV-BAT17-BR2-1"
   ],
   [
    33,
    "9SV-BAT17-BR2-4-01"
   ]
  ],
  "story_1348_Index_father_Phase2Appearance": [
   [
    7,
    "9SV-BAT17-BR1-1-01"
   ],
   [
    7,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    7,
    "9SV-BAT17-BR1-1-04"
   ],
   [
    8,
    "9SV-BAT17-BR1-2-01"
   ],
   [
    8,
    "9SV-BAT17-BR1-2-03"
   ],
   [
    8,
    "9SV-BAT17-BR1-3-02"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-02"
   ],
   [
    9,
    "9SV-BAT17-BR1-3-03"
   ],
   [
    9,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT17-BR4-2"
   ],
   [
    10,
    "9SV-BAT17-BR4-2-03"
   ],
   [
    10,
    "9SV-BAT17-BR5-2-01"
   ],
   [
    11,
    "9SV-BAT17-BR1-1"
   ],
   [
    11,
    "9SV-BAT17-BR1-1-01"
   ],
   [
    11,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    12,
    "9SV-BAT17-BR2-1"
   ],
   [
    12,
    "9SV-BAT17-BR2-1-01"
   ],
   [
    12,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    13,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    13,
    "9SV-BAT17-BR2-4-01"
   ],
   [
    13,
    "9SV-BAT17-BR3-1-06"
   ],
   [
    14,
    "9SV-BAT17-BR1-2-01"
   ],
   [
    14,
    "9SV-BAT17-BR1-2-04"
   ],
   [
    14,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-02"
   ],
   [
    15,
    "9SV-BAT17-BR1-3-03"
   ],
   [
    15,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    16,
    "9SV-BAT17-BR2-2-01"
   ],
   [
    16,
    "9SV-BAT17-BR3-2-08"
   ],
   [
    16,
    "9SV-BAT17-BR4-2"
   ],
   [
    16,
    "9SV-BAT17-BR4-2-03"
   ],
   [
    20,
    "9SV-BAT17-BR1-2-03"
   ],
   [
    20,
    "9SV-BAT17-BR1-3-01"
   ],
   [
    20,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    21,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    21,
    "9SV-BAT17-BR1-1-04"
   ],
   [
    21,
    "9SV-BAT17-BR2-1-01"
   ],
   [
    21,
    "9SV-BAT17-BR2-1-02"
   ],
   [
    21,
    "9SV-BAT17-BR5-2-01"
   ],
   [
    32,
    "9SV-BAT17-BR1-1-03"
   ],
   [
    32,
    "9SV-BAT17-BR2-1"
   ],
   [
    33,
    "9SV-BAT17-BR1-2-02"
   ],
   [
    33,
    "9SV-BAT17-BR2-1"
   ],
   [
    33,
    "9SV-BAT17-BR2-4-01"
   ]
  ],
  "story_1353_Pinky_DiscipleAppearance": [
   [
    8,
    "9SV-BAT4-BR_2"
   ],
   [
    9,
    "9SV-BAT4-BR_1-01"
   ],
   [
    9,
    "9SV-BAT4-BR_3-02"
   ],
   [
    10,
    "9SV-BAT4-BR_2-02"
   ],
   [
    10,
    "9SV-BAT4-BR_2-03"
   ],
   [
    11,
    "9SV-BAT4-BR_1-03"
   ],
   [
    13,
    "9SV-BAT4-BR_3-01"
   ],
   [
    15,
    "9SV-BAT4-BR_2-04"
   ],
   [
    15,
    "9SV-BAT4-BR_3-04"
   ],
   [
    16,
    "9SV-BAT4-BR_1-02"
   ],
   [
    16,
    "9SV-BAT4-BR_2-05"
   ],
   [
    16,
    "9SV-BAT4-BR_3-01"
   ],
   [
    17,
    "9SV-BAT4-BR_2"
   ],
   [
    17,
    "9SV-BAT4-BR_2-04"
   ],
   [
    17,
    "9SV-BAT4-BR_3-04"
   ],
   [
    37,
    "9SV-BAT4-BR_2"
   ]
  ],
  "story_1354_RingFinger_DiscipleAppearance": [
   [
    7,
    "9SV-BAT16-05-1"
   ],
   [
    7,
    "9SV-BAT16-05-2"
   ],
   [
    7,
    "9SV-BAT16-BR1-01"
   ],
   [
    7,
    "9SV-BAT16-BR1-05"
   ],
   [
    8,
    "9SV-BAT16-BR2-1-01"
   ],
   [
    8,
    "9SV-BAT16-BR2-2-02"
   ],
   [
    9,
    "9SV-BAT16-BR1-04"
   ],
   [
    9,
    "9SV-BAT16-BR1-05"
   ],
   [
    9,
    "9SV-BAT16-BR2-2-03"
   ],
   [
    9,
    "9SV-BAT16-BR3-1-04"
   ],
   [
    10,
    "9SV-BAT16-05-2"
   ],
   [
    10,
    "9SV-BAT16-05-4-01"
   ],
   [
    11,
    "9SV-BAT16-06-1"
   ],
   [
    11,
    "9SV-BAT16-06-2"
   ],
   [
    11,
    "9SV-BAT16-06-6-01"
   ],
   [
    17,
    "9SV-BAT16-BR2-2-02"
   ],
   [
    17,
    "9SV-BAT16-BR3-3-02"
   ],
   [
    37,
    "9SV-BAT16-05-3-01"
   ],
   [
    37,
    "9SV-BAT16-05-5-01"
   ]
  ],
  "story_1355_Index_DiscipleAppearance": [
   [
    7,
    "9SV-BAT18-BR1-1"
   ],
   [
    7,
    "9SV-BAT18-BR1-1-03"
   ],
   [
    8,
    "9SV-BAT18-BR3-3"
   ],
   [
    9,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    9,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    9,
    "9SV-BAT18-BR3-2"
   ],
   [
    10,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR3-1-01"
   ],
   [
    11,
    "9SV-BAT18-BR1-1-02"
   ],
   [
    11,
    "9SV-BAT18-BR3-2"
   ],
   [
    12,
    "9SV-BAT18-BR1-1-02"
   ],
   [
    12,
    "9SV-BAT18-BR3-2"
   ]
  ],
  "story_1355_Index_Disciple_NormalAppearance": [
   [
    7,
    "9SV-BAT18-BR2-1-02"
   ],
   [
    8,
    "9SV-BAT18-BR2-1"
   ],
   [
    8,
    "9SV-BAT18-BR2-1-01"
   ],
   [
    8,
    "9SV-BAT18-BR2-3"
   ],
   [
    9,
    "9SV-BAT18-BR1-1-03"
   ],
   [
    9,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    9,
    "9SV-BAT18-BR3-3-01"
   ],
   [
    10,
    "9SV-BAT18-BR1-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR2-1-03"
   ],
   [
    10,
    "9SV-BAT18-BR2-1-04"
   ],
   [
    10,
    "9SV-BAT18-BR2-3-04"
   ],
   [
    10,
    "9SV-BAT18-BR3-3-01"
   ],
   [
    17,
    "9SV-BAT18-BR2-1-02"
   ],
   [
    17,
    "9SV-BAT18-BR2-2"
   ]
  ],
  "story_1450_Distorted_ChoiAppearance": [
   [
    24,
    "952SV-007"
   ]
  ],
  "story_1450_Distorted_ChoiAppearance2p": [
   [
    10,
    "952SV-001"
   ],
   [
    14,
    "952SV-002"
   ],
   [
    24,
    "952SV-007"
   ]
  ],
  "story_1465_LaNoirContemporaryAppearance": [
   [
    12,
    "10SV-159"
   ]
  ],
  "story_1466_LaRougeHighdomesticAppearance": [
   [
    11,
    "10SV-147"
   ],
   [
    11,
    "10SV-147-01"
   ]
  ],
  "story_1474_B1SabsalPuppetAppearance": [
   [
    7,
    "10SV-001"
   ],
   [
    7,
    "10SV-001-01"
   ],
   [
    8,
    "10SV-002_1"
   ],
   [
    8,
    "10SV-002_1-03"
   ],
   [
    9,
    "10SV-003_1"
   ],
   [
    9,
    "10SV-003_2"
   ],
   [
    10,
    "10SV-004"
   ],
   [
    11,
    "10SV-005"
   ],
   [
    12,
    "10SV-006"
   ],
   [
    13,
    "10SV-007"
   ],
   [
    14,
    "10SV-008_a"
   ],
   [
    15,
    "10SV-009"
   ]
  ],
  "story_1483_4F_LeNoir_Shoes_BAppearance": [
   [
    9,
    "10SV-166"
   ]
  ],
  "story_1484_Buffet_ImmatureAppearance": [
   [
    7,
    "10SV-022-1-01"
   ],
   [
    8,
    "10SV-022-1-03"
   ],
   [
    8,
    "10SV-022-2-03"
   ],
   [
    9,
    "10SV-024-01"
   ],
   [
    10,
    "10SV-022-2-06"
   ],
   [
    10,
    "10SV-022-3-02"
   ],
   [
    11,
    "10SV-026"
   ],
   [
    12,
    "10SV-027"
   ],
   [
    13,
    "10SV-022-2-05"
   ],
   [
    14,
    "10SV-029"
   ],
   [
    15,
    "10SV-022-2-04"
   ],
   [
    16,
    "10SV-031"
   ],
   [
    17,
    "10SV-022-2-01"
   ],
   [
    17,
    "10SV-022-2-02"
   ],
   [
    17,
    "10SV-022-2-04"
   ],
   [
    24,
    "10SV-032"
   ],
   [
    25,
    "10SV-022-2-01"
   ],
   [
    25,
    "10SV-022-2-02"
   ],
   [
    25,
    "10SV-022-2-05"
   ],
   [
    26,
    "10SV-034"
   ],
   [
    37,
    "10SV-022-2-03"
   ],
   [
    37,
    "10SV-022-2-06"
   ],
   [
    37,
    "10SV-032"
   ]
  ],
  "story_1485_WarderAppearance": [
   [
    9,
    "10SV-120_B"
   ],
   [
    10,
    "10SV-121"
   ],
   [
    11,
    "10SV-123"
   ]
  ],
  "story_1486_Warder_2pAppearance": [
   [
    12,
    "10SV-129_A"
   ],
   [
    13,
    "10SV-128_A"
   ],
   [
    13,
    "10SV-128_B"
   ],
   [
    13,
    "10SV-128_C"
   ]
  ],
  "story_1487_Warder_3pAppearance": [
   [
    12,
    "10SV-137_c"
   ],
   [
    13,
    "10SV-140"
   ],
   [
    14,
    "10SV-141"
   ]
  ],
  "story_1495_3F_ScissorsAppearance": [
   [
    7,
    "10SV-156_2_1-01"
   ],
   [
    7,
    "10SV-156_2_1-05"
   ],
   [
    8,
    "10SV-156_2_2-01"
   ],
   [
    8,
    "10SV-156_2_2-04"
   ],
   [
    8,
    "10SV-156_2_2-05"
   ],
   [
    9,
    "10SV-150-01"
   ],
   [
    9,
    "10SV-150-02"
   ],
   [
    9,
    "10SV-150-03"
   ],
   [
    9,
    "10SV-150-04"
   ],
   [
    10,
    "10SV-151-01"
   ],
   [
    10,
    "10SV-151-02"
   ],
   [
    10,
    "10SV-151-03"
   ],
   [
    10,
    "10SV-151-04"
   ],
   [
    11,
    "10SV-152_a-01"
   ],
   [
    11,
    "10SV-152_a-02"
   ],
   [
    12,
    "10SV-153_a-01"
   ],
   [
    12,
    "10SV-153_b-02"
   ],
   [
    12,
    "10SV-153_b-03"
   ],
   [
    12,
    "10SV-153_b-04"
   ],
   [
    12,
    "10SV-153_b-05"
   ],
   [
    17,
    "10SV-156_2_3-02"
   ],
   [
    17,
    "10SV-156_2_3-04"
   ],
   [
    17,
    "10SV-156_2_3-05"
   ]
  ],
  "story_1496_B2_Needle_KingAppearance": [
   [
    13,
    "10SV-095"
   ],
   [
    15,
    "10SV-097"
   ],
   [
    16,
    "10SV-098"
   ]
  ],
  "story_1503_BlackThreadAppearance": [
   [
    7,
    "10SV-012"
   ],
   [
    7,
    "10SV-012-02"
   ],
   [
    8,
    "10SV-013"
   ],
   [
    9,
    "10SV-014"
   ],
   [
    10,
    "10SV-015"
   ],
   [
    10,
    "10SV-015-1"
   ],
   [
    10,
    "10SV-015-2"
   ],
   [
    11,
    "10SV-016-03"
   ],
   [
    12,
    "10SV-017"
   ],
   [
    13,
    "10SV-018"
   ],
   [
    14,
    "10SV-019"
   ],
   [
    14,
    "10SV-019-03"
   ],
   [
    17,
    "10SV-019-01"
   ],
   [
    17,
    "10SV-019-02"
   ],
   [
    17,
    "10SV-019-04"
   ],
   [
    37,
    "10SV-013-02"
   ]
  ],
  "story_1517_Buffet_PerfectAppearance": [
   [
    7,
    "10SV-050-01"
   ],
   [
    7,
    "10SV-050-03"
   ],
   [
    8,
    "10SV-051_1"
   ],
   [
    8,
    "10SV-051_2"
   ],
   [
    9,
    "10SV-052_1"
   ],
   [
    9,
    "10SV-052_2"
   ],
   [
    10,
    "10SV-053_2"
   ],
   [
    11,
    "10SV-054"
   ],
   [
    13,
    "10SV-056_1"
   ],
   [
    13,
    "10SV-056_2"
   ],
   [
    13,
    "10SV-056_3"
   ],
   [
    14,
    "10SV-057_1"
   ],
   [
    14,
    "10SV-057_2"
   ],
   [
    27,
    "10SV-066"
   ]
  ],
  "story_1522_JeanneAppearance": [
   [
    7,
    "10SV-088_a-02"
   ],
   [
    7,
    "10SV-088_a-03"
   ],
   [
    8,
    "10SV-088_b"
   ],
   [
    8,
    "10SV-088_b-01"
   ],
   [
    9,
    "10SV-073"
   ],
   [
    9,
    "10SV-088_b-06"
   ],
   [
    17,
    "10SV-088_a"
   ],
   [
    17,
    "10SV-088_c"
   ],
   [
    17,
    "10SV-088_c-01"
   ]
  ],
  "story_1523_Jeanne2pAppearance": [
   [
    10,
    "10SV-088_c-01"
   ],
   [
    10,
    "10SV-088_c-03"
   ],
   [
    11,
    "10SV-078_a"
   ],
   [
    11,
    "10SV-078_b"
   ],
   [
    11,
    "10SV-078_c"
   ],
   [
    17,
    "10SV-088_a-01"
   ],
   [
    17,
    "10SV-088_c-02"
   ]
  ],
  "story_1524_Jeanne3pAppearance": [
   [
    8,
    "10SV-087"
   ],
   [
    8,
    "10SV-087-01"
   ],
   [
    8,
    "10SV-087-02"
   ]
  ],
  "story_1580_SalvadorAppearance": [
   [
    7,
    "85SV-013_1_1-03"
   ],
   [
    7,
    "85SV-013_2_1-02"
   ],
   [
    7,
    "85SV-013_2_3-02"
   ],
   [
    8,
    "85SV-013_1_1-04"
   ],
   [
    8,
    "85SV-013_1_2-01"
   ],
   [
    8,
    "85SV-013_1_2-04"
   ],
   [
    8,
    "85SV-013_2_1-03"
   ],
   [
    8,
    "85SV-013_2_3-03"
   ],
   [
    9,
    "85SV-013_3_1-01"
   ],
   [
    9,
    "85SV-013_3_2-01"
   ],
   [
    9,
    "85SV-013_3_3"
   ],
   [
    9,
    "85SV-014"
   ],
   [
    10,
    "85SV-013_2_3"
   ],
   [
    10,
    "85SV-013_2_4"
   ],
   [
    10,
    "85SV-015"
   ],
   [
    11,
    "85SV-013_1_2-02"
   ],
   [
    11,
    "85SV-013_1_2-03"
   ],
   [
    12,
    "85SV-013_1_1-04"
   ],
   [
    12,
    "85SV-013_2_1-03"
   ],
   [
    17,
    "85SV-013_1_1-02"
   ],
   [
    17,
    "85SV-013_2_2-02"
   ],
   [
    17,
    "85SV-013_2_2-03"
   ],
   [
    37,
    "85SV-013_1_1-03"
   ],
   [
    37,
    "85SV-013_2_3-02"
   ]
  ],
  "story_1581_YunaAppearance": [
   [
    7,
    "85SV-022_1_2"
   ],
   [
    7,
    "85SV-022_1_2-01"
   ],
   [
    8,
    "85SV-022_1-02"
   ],
   [
    8,
    "85SV-022_1_2-01"
   ],
   [
    9,
    "85SV-022_1-02"
   ],
   [
    9,
    "85SV-022_2-01"
   ],
   [
    9,
    "85SV-023"
   ],
   [
    10,
    "85SV-022_1_2"
   ],
   [
    10,
    "85SV-022_1_2-02"
   ],
   [
    11,
    "85SV-024_2"
   ],
   [
    12,
    "85SV-024_3"
   ],
   [
    13,
    "85SV-022_1"
   ],
   [
    13,
    "85SV-022_1_2-02"
   ],
   [
    17,
    "85SV-022_1-01"
   ],
   [
    17,
    "85SV-022_1_1-01"
   ],
   [
    17,
    "85SV-022_1_1-02"
   ],
   [
    37,
    "85SV-022_1-02"
   ],
   [
    37,
    "85SV-024_1-03"
   ]
  ],
  "story_1582_PhilipAppearance": [
   [
    7,
    "85SV-030_1_1"
   ],
   [
    7,
    "85SV-030_1_2"
   ],
   [
    8,
    "85SV-030_1_1-01"
   ],
   [
    8,
    "85SV-030_1_2"
   ],
   [
    8,
    "85SV-030_1_3-01"
   ],
   [
    9,
    "85SV-030_2_2"
   ],
   [
    9,
    "85SV-031"
   ],
   [
    10,
    "85SV-036"
   ],
   [
    17,
    "85SV-030_1_2"
   ],
   [
    17,
    "85SV-030_2_1"
   ],
   [
    17,
    "85SV-030_2_1-01"
   ]
  ],
  "story_1583_OscarAppearance": [
   [
    7,
    "85SV-045_2_1"
   ],
   [
    7,
    "85SV-045_2_2-01"
   ],
   [
    8,
    "85SV-046_5"
   ],
   [
    8,
    "85SV-046_5-01"
   ],
   [
    9,
    "85SV-045_2_1-01"
   ],
   [
    9,
    "85SV-046_6"
   ],
   [
    10,
    "85SV-045_1_1-02"
   ],
   [
    10,
    "85SV-045_1_2"
   ],
   [
    11,
    "85SV-048_3-01"
   ],
   [
    11,
    "85SV-048_6"
   ],
   [
    11,
    "85SV-054_1_1-01"
   ],
   [
    11,
    "85SV-063_1_2-01"
   ],
   [
    17,
    "85SV-045_1_1"
   ],
   [
    17,
    "85SV-045_2_1"
   ],
   [
    17,
    "85SV-045_2_1-01"
   ],
   [
    37,
    "85SV-045_2_1-01"
   ],
   [
    37,
    "85SV-045_2_3-01"
   ]
  ],
  "story_1584_PamelyAppearance": [
   [
    7,
    "85SV-054_2_1-01"
   ],
   [
    7,
    "85SV-054_2_4-02"
   ],
   [
    8,
    "85SV-054_2_2-01"
   ],
   [
    8,
    "85SV-054_2_2-02"
   ],
   [
    8,
    "85SV-054_2_3-01"
   ],
   [
    9,
    "85SV-054_2_1"
   ],
   [
    9,
    "85SV-054_2_3"
   ],
   [
    9,
    "85SV-054_2_4"
   ],
   [
    9,
    "85SV-054_2_4-01"
   ],
   [
    10,
    "85SV-055"
   ],
   [
    10,
    "85SV-063_1_2"
   ],
   [
    10,
    "85SV-063_2_3-02"
   ],
   [
    11,
    "85SV-054_1_1-01"
   ],
   [
    11,
    "85SV-054_1_2-01"
   ],
   [
    11,
    "85SV-054_1_2-02"
   ],
   [
    11,
    "85SV-054_2_2"
   ],
   [
    11,
    "85SV-054_2_3-02"
   ],
   [
    11,
    "85SV-054_2_4-02"
   ],
   [
    11,
    "85SV-056"
   ],
   [
    11,
    "85SV-063_1_1-01"
   ],
   [
    11,
    "85SV-063_1_1-02"
   ],
   [
    11,
    "85SV-063_1_2-02"
   ],
   [
    11,
    "85SV-063_2_2-01"
   ],
   [
    11,
    "85SV-063_2_2-02"
   ],
   [
    11,
    "85SV-063_2_3-02"
   ],
   [
    11,
    "85SV-065_2"
   ],
   [
    17,
    "85SV-054_1_1"
   ],
   [
    17,
    "85SV-054_1_1-02"
   ],
   [
    17,
    "85SV-054_2_1-02"
   ],
   [
    37,
    "85SV-054_1_2"
   ]
  ],
  "story_1585_PamelaAppearance": [
   [
    7,
    "85SV-063_1_1-02"
   ],
   [
    7,
    "85SV-063_1_2-02"
   ],
   [
    8,
    "85SV-063_1_1-01"
   ],
   [
    8,
    "85SV-063_2_2-01"
   ],
   [
    9,
    "85SV-063_1_2-01"
   ],
   [
    9,
    "85SV-063_2_2"
   ],
   [
    9,
    "85SV-063_2_2-02"
   ],
   [
    10,
    "85SV-054_1_2"
   ],
   [
    10,
    "85SV-054_2_2-02"
   ],
   [
    10,
    "85SV-064"
   ],
   [
    11,
    "85SV-054_1_1-01"
   ],
   [
    11,
    "85SV-054_1_2-01"
   ],
   [
    11,
    "85SV-054_2_1"
   ],
   [
    11,
    "85SV-054_2_4"
   ],
   [
    11,
    "85SV-054_2_4-01"
   ],
   [
    11,
    "85SV-056"
   ],
   [
    11,
    "85SV-063_1_2"
   ],
   [
    11,
    "85SV-063_1_2-01"
   ],
   [
    11,
    "85SV-063_1_2-02"
   ],
   [
    11,
    "85SV-063_2_1-02"
   ],
   [
    11,
    "85SV-063_2_2-02"
   ],
   [
    11,
    "85SV-065_2"
   ],
   [
    12,
    "85SV-054_1_2-01"
   ],
   [
    12,
    "85SV-054_2_1-01"
   ],
   [
    12,
    "85SV-054_2_2"
   ],
   [
    12,
    "85SV-054_2_3-02"
   ],
   [
    12,
    "85SV-054_2_4-02"
   ],
   [
    12,
    "85SV-063_2_2"
   ],
   [
    12,
    "85SV-066"
   ],
   [
    17,
    "85SV-063_2_1"
   ],
   [
    17,
    "85SV-063_2_1-01"
   ],
   [
    17,
    "85SV-063_2_1-02"
   ],
   [
    37,
    "85SV-063_1_1-02"
   ],
   [
    37,
    "85SV-063_2_3-02"
   ]
  ],
  "story_1587_Philip_AwakenAppearance": [
   [
    7,
    "85SV-030_1_2-01"
   ],
   [
    7,
    "85SV-030_2_1-01"
   ],
   [
    8,
    "85SV-030_1_1"
   ],
   [
    8,
    "85SV-030_1_2"
   ],
   [
    8,
    "85SV-030_2_2-01"
   ],
   [
    9,
    "85SV-041"
   ],
   [
    10,
    "85SV-030_1_1"
   ],
   [
    10,
    "85SV-030_1_2"
   ],
   [
    17,
    "85SV-030_1_1"
   ],
   [
    17,
    "85SV-030_2_1"
   ],
   [
    17,
    "85SV-030_2_1-01"
   ]
  ],
  "story_30501_Meursault_KimSatGatAwakenAppearance": [
   [
    7,
    "battle_s2_30501_1_1-02"
   ],
   [
    7,
    "battle_s2_30501_1_2-01"
   ],
   [
    8,
    "battle_s2_30501_1_1-05"
   ],
   [
    8,
    "battle_s2_30501_1_2-04"
   ],
   [
    8,
    "battle_s2_30501_1_2-05"
   ],
   [
    9,
    "battle_s3_30501_1"
   ],
   [
    10,
    "battle_s2_30501_1_1-01"
   ],
   [
    10,
    "battle_s2_30501_1_1-02"
   ],
   [
    10,
    "battle_s2_30501_1_1-04"
   ],
   [
    10,
    "battle_s3_30501_1"
   ],
   [
    10,
    "battle_s3_30501_2"
   ],
   [
    17,
    "battle_s2_30501_1_1-04"
   ],
   [
    17,
    "battle_s2_30501_1_2-03"
   ]
  ],
  "story_400002_LindaiyuAppearance": [
   [
    7,
    "8SV-BR-F-001"
   ],
   [
    8,
    "8SV-BR-F-001-01"
   ],
   [
    9,
    "8SV-BR-F-001"
   ],
   [
    9,
    "8SV-BR-F-001-01"
   ],
   [
    9,
    "8SV-BR-F-001-02"
   ],
   [
    9,
    "8SV-BR-F-001-03"
   ],
   [
    17,
    "8SV-BR-F-001-01"
   ]
  ],
  "story_400003_QueenOfHatred": [
   [
    7,
    "6SV-019-001-01"
   ],
   [
    7,
    "6SV-019-003"
   ],
   [
    8,
    "6SV-019-004"
   ],
   [
    9,
    "6SV-018-04"
   ],
   [
    9,
    "6SV-019-002-01"
   ],
   [
    9,
    "6SV-019-002-02"
   ],
   [
    9,
    "6SV-020-001"
   ],
   [
    10,
    "6SV-023"
   ],
   [
    11,
    "6SV-024"
   ],
   [
    12,
    "6SV-025"
   ],
   [
    13,
    "6SV-026"
   ],
   [
    17,
    "6SV-018-04"
   ],
   [
    17,
    "6SV-019-001-01"
   ],
   [
    17,
    "6SV-019-002-02"
   ],
   [
    37,
    "6SV-019-001-01"
   ],
   [
    37,
    "6SV-019-002-01"
   ]
  ],
  "story_400005_Jiashichun_CultivationAppearance": [
   [
    9,
    "battle_react_400005_301"
   ],
   [
    11,
    "battle_react_400005_402"
   ],
   [
    16,
    "battle_react_400005_303"
   ],
   [
    16,
    "battle_react_400005_304"
   ],
   [
    16,
    "battle_react_400005_305"
   ]
  ],
  "story_400006_VespaAppearance": [
   [
    7,
    "9SV-BAT1-03_1"
   ],
   [
    7,
    "9SV-BAT1-03_2-01"
   ],
   [
    8,
    "9SV-BAT1-03_2-04"
   ],
   [
    8,
    "9SV-BAT1-04_1-02"
   ],
   [
    9,
    "9SV-BAT1-04_2"
   ],
   [
    11,
    "9SV-BAT1-06_2-01"
   ],
   [
    12,
    "9SV-BAT1-03_1"
   ],
   [
    12,
    "9SV-BAT1-04_1-02"
   ],
   [
    12,
    "9SV-BAT1-06_1-01"
   ],
   [
    14,
    "9SV-BAT1-03_1-03"
   ],
   [
    14,
    "9SV-BAT1-05_3-01"
   ],
   [
    14,
    "9SV-BAT1-05_3-03"
   ],
   [
    14,
    "9SV-BAT1-BR4-2-01"
   ],
   [
    15,
    "9SV-BAT1-BR3-1"
   ],
   [
    15,
    "9SV-BAT1-BR3-2"
   ],
   [
    15,
    "9SV-BAT1-BR3-3"
   ],
   [
    15,
    "9SV-BAT1-BR3-5"
   ],
   [
    15,
    "9SV-BAT1-BR4-2"
   ],
   [
    16,
    "9SV-BAT1-BR4-3"
   ],
   [
    16,
    "9SV-BAT1-BR4-3-01"
   ],
   [
    16,
    "9SV-BAT1-BR4-4"
   ],
   [
    16,
    "9SV-BAT1-BR4-5-01"
   ],
   [
    16,
    "9SV-BAT1-BR4-6"
   ]
  ],
  "story_400007_LCE_AlyssaAppearance": [
   [
    7,
    "9SV-BAT11-BR1"
   ],
   [
    8,
    "9SV-BAT11-BR1-04"
   ],
   [
    8,
    "9SV-BAT11-BR1-07"
   ],
   [
    8,
    "9SV-BAT11-BR1-08"
   ],
   [
    9,
    "9SV-BAT11-03"
   ],
   [
    10,
    "9SV-BAT11-04-2"
   ],
   [
    10,
    "battle_s3_10211_1_4-02"
   ],
   [
    17,
    "9SV-BAT11-BR1"
   ],
   [
    37,
    "9SV-BAT11-BR1-07"
   ]
  ],
  "story_400008_LCE_HoheheimAppearance": [
   [
    7,
    "9SV-BAT5-BR1-1-05"
   ],
   [
    7,
    "9SV-BAT5-BR1-1-06"
   ],
   [
    8,
    "9SV-BAT5-BR1-1"
   ],
   [
    8,
    "9SV-BAT5-BR2-2"
   ],
   [
    8,
    "9SV-BAT5-BR2-2-01"
   ],
   [
    9,
    "9SV-BAT5-BR2-2"
   ],
   [
    9,
    "9SV-BAT5-BR2-2-01"
   ],
   [
    9,
    "9SV-BAT5-BR2-2-02"
   ],
   [
    9,
    "9SV-BAT5-BR2-3-02"
   ],
   [
    17,
    "9SV-BAT5-BR1-1-05"
   ]
  ],
  "story_400010_MosesAppearance": [
   [
    7,
    "9SV-BAT2-BR1-2"
   ],
   [
    7,
    "9SV-BAT2-BR1-3-03"
   ],
   [
    8,
    "9SV-BAT2-BR1-2-04"
   ],
   [
    9,
    "9SV-BAT2-BR1-2-02"
   ],
   [
    10,
    "9SV-BAT2-BR1-2-03"
   ],
   [
    10,
    "9SV-BAT2-BR1-4"
   ],
   [
    11,
    "9SV-BAT2-BR1-2-04"
   ],
   [
    11,
    "9SV-BAT2-BR2-3"
   ],
   [
    15,
    "9SV-BAT2-BR2-1"
   ],
   [
    15,
    "9SV-BAT2-BR2-2-01"
   ],
   [
    16,
    "9SV-BAT2-BR2-4-03"
   ],
   [
    17,
    "9SV-BAT2-BR1-3-03"
   ],
   [
    17,
    "9SV-BAT2-BR1-4-03"
   ]
  ],
  "story_400011_EzraAppearance": [
   [
    7,
    "9SV-BAT6-BR1-2"
   ],
   [
    7,
    "9SV-BAT6-BR1-3"
   ],
   [
    8,
    "9SV-BAT6-BR3-1"
   ],
   [
    8,
    "9SV-BAT6-BR3-2-01"
   ],
   [
    8,
    "9SV-BAT6-BR3-3"
   ],
   [
    9,
    "9SV-BAT6-BR3-6"
   ],
   [
    9,
    "9SV-BAT6-BR3-7"
   ],
   [
    9,
    "9SV-BAT6-BR3-8"
   ],
   [
    10,
    "9SV-BAT6-BR2-2"
   ],
   [
    11,
    "9SV-BAT6-BR4-11"
   ],
   [
    11,
    "9SV-BAT6-BR4-6"
   ],
   [
    11,
    "9SV-BAT6-BR4-7"
   ],
   [
    11,
    "9SV-BAT6-BR4-9"
   ],
   [
    17,
    "9SV-BAT6-BR1-2"
   ],
   [
    17,
    "9SV-BAT6-BR3-2-01"
   ],
   [
    17,
    "9SV-BAT6-BR3-5"
   ],
   [
    17,
    "9SV-BAT6-BR3-5-01"
   ],
   [
    17,
    "9SV-BAT6-BR4-4"
   ],
   [
    37,
    "9SV-BAT6-BR3-2-01"
   ],
   [
    37,
    "9SV-BAT6-BR3-5"
   ],
   [
    37,
    "9SV-BAT6-BR3-6"
   ],
   [
    37,
    "9SV-BAT6-BR4-6"
   ],
   [
    37,
    "9SV-BAT6-BR4-7"
   ]
  ],
  "story_400012_VergiliusAppearance": [
   [
    7,
    "9SV-BAT10-BR5-1"
   ],
   [
    8,
    "9SV-BAT10-BR11-1"
   ],
   [
    9,
    "9SV-BAT10-BR1-1"
   ],
   [
    9,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT10-BR1-1"
   ],
   [
    10,
    "9SV-BAT10-BR2-2-02"
   ],
   [
    11,
    "9SV-BAT10-BR11-1"
   ],
   [
    11,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    11,
    "9SV-BAT10-BR2-2-03"
   ],
   [
    17,
    "9SV-BAT10-BR1-1"
   ],
   [
    17,
    "9SV-BAT10-BR5-1"
   ]
  ],
  "story_400012_Vergilius_EgoAppearance": [
   [
    7,
    "9SV-BAT10-BR11-1-01"
   ],
   [
    7,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    8,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    9,
    "9SV-BAT10-BR1-1"
   ],
   [
    9,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    10,
    "9SV-BAT10-BR4-2-02"
   ],
   [
    10,
    "9SV-BAT10-BR5-1"
   ],
   [
    11,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    11,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    11,
    "9SV-BAT10-BR4-2-04"
   ],
   [
    11,
    "9SV-BAT10-BR4-3-04"
   ],
   [
    11,
    "9SV-BAT10-BR9-2"
   ],
   [
    17,
    "9SV-BAT10-BR11-1-01"
   ],
   [
    17,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    17,
    "9SV-BAT10-BR5-1"
   ]
  ],
  "story_400013_Sinclair_FutureAppearance": [
   [
    7,
    "9SV-BAT12-BR1-1"
   ],
   [
    7,
    "9SV-BAT12-BR1-2-03"
   ],
   [
    8,
    "9SV-BAT12-BR2-1-02"
   ],
   [
    8,
    "9SV-BAT12-BR2-3-01"
   ],
   [
    8,
    "9SV-BAT12-BR3-1"
   ],
   [
    9,
    "9SV-BAT12-BR3-7"
   ],
   [
    9,
    "9SV-BAT12-BR3-7-01"
   ],
   [
    10,
    "9SV-BAT12-04-3"
   ],
   [
    10,
    "9SV-BAT12-04-5-01"
   ],
   [
    11,
    "9SV-BAT12-05-3"
   ],
   [
    12,
    "9SV-BAT12-BR4-1"
   ],
   [
    12,
    "9SV-BAT12-BR4-2-01"
   ],
   [
    17,
    "9SV-BAT12-BR1-1"
   ],
   [
    17,
    "9SV-BAT12-BR1-1-01"
   ],
   [
    17,
    "9SV-BAT12-BR1-2-03"
   ],
   [
    17,
    "9SV-BAT12-BR3-1-03"
   ],
   [
    37,
    "9SV-BAT12-BR1-2-01"
   ]
  ],
  "story_400025_YiSang_KidAppearance": [
   [
    7,
    "battle_s2_400025_1"
   ],
   [
    8,
    "battle_s2_400025_3"
   ],
   [
    8,
    "battle_s2_400025_9"
   ],
   [
    9,
    "battle_s2_400025_6"
   ],
   [
    9,
    "battle_s3_400025_1"
   ],
   [
    17,
    "battle_s2_400025_3"
   ]
  ],
  "story_400026_Faust_KidAppearance": [
   [
    7,
    "battle_s2_400026_1"
   ],
   [
    8,
    "battle_s2_400026_2"
   ],
   [
    8,
    "battle_s2_400026_5"
   ],
   [
    9,
    "battle_s2_400026_4"
   ],
   [
    9,
    "battle_s2_400026_5"
   ],
   [
    9,
    "battle_s2_400026_8"
   ],
   [
    17,
    "battle_s2_400026_1"
   ]
  ],
  "story_400027_Donquixote_KidAppearance": [
   [
    7,
    "battle_s2_400027_1"
   ],
   [
    8,
    "battle_s2_400027_2"
   ],
   [
    9,
    "battle_s2_400027_2"
   ],
   [
    9,
    "battle_s3_400027_1"
   ],
   [
    17,
    "battle_s2_400027_1"
   ]
  ],
  "story_400028_Ryoshu_KidAppearance": [
   [
    7,
    "battle_s2_400028_1"
   ],
   [
    8,
    "battle_s2_400028_3"
   ],
   [
    8,
    "battle_s2_400028_6"
   ],
   [
    9,
    "battle_s2_400028_8"
   ],
   [
    9,
    "battle_s3_400028_1"
   ],
   [
    17,
    "battle_s2_400028_3"
   ],
   [
    17,
    "battle_s2_400028_5"
   ]
  ],
  "story_400029_Meursault_KidAppearance": [
   [
    7,
    "battle_s2_400029_1"
   ],
   [
    7,
    "battle_s2_400029_6"
   ],
   [
    8,
    "battle_s2_400029_1"
   ],
   [
    8,
    "battle_s2_400029_7"
   ],
   [
    9,
    "battle_s2_400029_1"
   ],
   [
    9,
    "battle_s2_400029_6"
   ],
   [
    9,
    "battle_s3_400029_1"
   ],
   [
    17,
    "battle_s2_400029_2"
   ],
   [
    17,
    "battle_s2_400029_4"
   ]
  ],
  "story_400030_Honglu_KidAppearance": [
   [
    7,
    "battle_s2_400030_1"
   ],
   [
    8,
    "battle_s2_400030_3"
   ],
   [
    8,
    "battle_s2_400030_4"
   ],
   [
    9,
    "battle_s2_400030_2"
   ],
   [
    9,
    "battle_s3_400030_1"
   ],
   [
    17,
    "battle_s2_400030_5"
   ],
   [
    17,
    "battle_s2_400030_6"
   ]
  ],
  "story_400031_Heathcliff_KidAppearance": [
   [
    7,
    "battle_s2_400031_8"
   ],
   [
    8,
    "battle_s2_400031_12"
   ],
   [
    8,
    "battle_s2_400031_4"
   ],
   [
    9,
    "battle_s2_400031_11"
   ],
   [
    9,
    "battle_s2_400031_15"
   ],
   [
    9,
    "battle_s3_400031_1"
   ],
   [
    17,
    "battle_s2_400031_1"
   ]
  ],
  "story_400032_Ishmael_KidAppearance": [
   [
    7,
    "battle_s2_400032_7"
   ],
   [
    8,
    "battle_s2_400032_4"
   ],
   [
    9,
    "battle_s2_400032_1"
   ],
   [
    9,
    "battle_s2_400032_8"
   ],
   [
    9,
    "battle_s3_400032_1"
   ],
   [
    17,
    "battle_s2_400032_5"
   ],
   [
    17,
    "battle_s2_400032_6"
   ]
  ],
  "story_400033_Rodion_KidAppearance": [
   [
    7,
    "battle_s2_400033_2"
   ],
   [
    8,
    "battle_s2_400033_3"
   ],
   [
    9,
    "battle_s2_400033_1"
   ],
   [
    9,
    "battle_s3_400033_1"
   ],
   [
    17,
    "battle_s2_400033_4"
   ]
  ],
  "story_400034_Sinclair_KidAppearance": [
   [
    7,
    "battle_s2_400034_1"
   ],
   [
    8,
    "battle_s2_400034_2"
   ],
   [
    8,
    "battle_s2_400034_3"
   ],
   [
    9,
    "battle_s2_400034_10"
   ],
   [
    9,
    "battle_s2_400034_6"
   ],
   [
    9,
    "battle_s3_400034_1"
   ],
   [
    17,
    "battle_s2_400035_4"
   ],
   [
    17,
    "battle_s2_400035_5"
   ]
  ],
  "story_400035_Outis_KidAppearance": [
   [
    7,
    "battle_s2_400035_1"
   ],
   [
    7,
    "battle_s2_400035_8"
   ],
   [
    8,
    "battle_s2_400035_10"
   ],
   [
    8,
    "battle_s2_400035_4"
   ],
   [
    8,
    "battle_s2_400035_6"
   ],
   [
    8,
    "battle_s2_400035_7"
   ],
   [
    9,
    "battle_s2_400035_11"
   ],
   [
    9,
    "battle_s2_400035_9"
   ],
   [
    17,
    "battle_s2_400035_12"
   ],
   [
    17,
    "battle_s2_400035_2"
   ]
  ],
  "story_400036_Gregor_KidAppearance": [
   [
    7,
    "battle_s2_400036_3"
   ],
   [
    8,
    "battle_s2_400036_1"
   ],
   [
    9,
    "battle_s3_400036_1"
   ],
   [
    17,
    "battle_s2_400036_4"
   ],
   [
    17,
    "battle_s2_400036_5"
   ]
  ],
  "story_400037_MiddleFinger_discipleAllyAppearance": [
   [
    7,
    "9SV-051-BR1-2-05"
   ],
   [
    7,
    "9SV-051-BR2-2-01"
   ],
   [
    8,
    "9SV-051-BR1-1-03"
   ],
   [
    8,
    "9SV-051-BR1-3"
   ],
   [
    8,
    "9SV-051-BR2-2-01"
   ],
   [
    9,
    "9SV-051-BR1-3-01"
   ],
   [
    9,
    "9SV-051-BR2-2-01"
   ],
   [
    10,
    "9SV-051-BR1-2-04"
   ],
   [
    10,
    "9SV-051-BR1-3-01"
   ],
   [
    10,
    "9SV-051-BR1-3-04"
   ],
   [
    10,
    "9SV-051-BR1-3-05"
   ],
   [
    11,
    "9SV-051-03"
   ],
   [
    11,
    "9SV-051-03-1"
   ],
   [
    11,
    "9SV-051-03-2"
   ],
   [
    11,
    "9SV-051-BR1-1"
   ],
   [
    11,
    "9SV-051-BR1-2"
   ],
   [
    11,
    "9SV-051-BR2-1"
   ],
   [
    11,
    "9SV-051-BR2-1-02"
   ],
   [
    11,
    "9SV-051-BR2-3"
   ],
   [
    12,
    "9SV-051-BR1-3-04"
   ],
   [
    12,
    "9SV-051-BR2-3"
   ],
   [
    17,
    "9SV-051-BR1-1-03"
   ],
   [
    17,
    "9SV-051-BR2-2-01"
   ],
   [
    17,
    "9SV-051-BR2-3"
   ]
  ],
  "story_400041_LittleBuffeAppearance": [
   [
    8,
    "10SV-039_1"
   ],
   [
    8,
    "10SV-039_2"
   ]
  ],
  "story_400041_LittleBuffe_2pAppearance": [
   [
    7,
    "10SV-038_a_1"
   ],
   [
    7,
    "10SV-038_a_2"
   ],
   [
    7,
    "10SV-038_b"
   ],
   [
    7,
    "10SV-038_b-01"
   ],
   [
    8,
    "10SV-039_1"
   ],
   [
    8,
    "10SV-039_2"
   ],
   [
    12,
    "10SV-044_a_1"
   ],
   [
    12,
    "10SV-044_a_2"
   ],
   [
    12,
    "10SV-044_a_3"
   ],
   [
    12,
    "10SV-044_b_1"
   ],
   [
    12,
    "10SV-044_b_2"
   ],
   [
    12,
    "10SV-044_b_3"
   ],
   [
    25,
    "10SV-040"
   ],
   [
    29,
    "10SV-044_a_1"
   ],
   [
    29,
    "10SV-044_a_2"
   ],
   [
    29,
    "10SV-044_a_3"
   ],
   [
    29,
    "10SV-044_b_1"
   ],
   [
    29,
    "10SV-044_b_2"
   ],
   [
    29,
    "10SV-044_b_3"
   ]
  ],
  "story_400041_LittleBuffe_3pAppearance": [
   [
    7,
    "10SV-038_a_1"
   ],
   [
    7,
    "10SV-038_a_2"
   ],
   [
    7,
    "10SV-038_b"
   ],
   [
    7,
    "10SV-038_b-01"
   ],
   [
    8,
    "10SV-040"
   ],
   [
    12,
    "10SV-044_a_1"
   ],
   [
    12,
    "10SV-044_a_2"
   ],
   [
    12,
    "10SV-044_a_3"
   ],
   [
    12,
    "10SV-044_b_1"
   ],
   [
    12,
    "10SV-044_b_2"
   ],
   [
    12,
    "10SV-044_b_3"
   ]
  ],
  "story_40501_Meursault_KimSatGatBeforeAppearance": [
   [
    7,
    "battle_s2_10508_1_2-01"
   ],
   [
    7,
    "battle_s2_10508_1_3"
   ],
   [
    8,
    "battle_s2_10508_1_1-01"
   ],
   [
    8,
    "battle_s3_10508_1_3-03"
   ],
   [
    9,
    "battle_s3_10508_1_1-01"
   ],
   [
    10,
    "battle_s3_10508_1_1-02"
   ],
   [
    10,
    "battle_s3_10508_1_2-01"
   ],
   [
    10,
    "battle_s3_10508_1_3-02"
   ],
   [
    10,
    "battle_s3_10508_1_3-03"
   ],
   [
    10,
    "battle_s3_10508_1_4"
   ],
   [
    10,
    "battle_s3_10508_1_4-03"
   ],
   [
    10,
    "battle_s3_10508_1_5"
   ],
   [
    17,
    "battle_s2_10508_1_2"
   ],
   [
    17,
    "battle_s3_10508_1_2-02"
   ]
  ],
  "story_8099_MiddleFinger_RicardoAppearance": [
   [
    7,
    "battle_8099_s3_1-01"
   ],
   [
    7,
    "battle_8099_s3_1-03"
   ],
   [
    8,
    "battle_8099_s3_1-05"
   ],
   [
    8,
    "battle_8099_s3_1-06"
   ],
   [
    9,
    "battle_8099_s2_1-01"
   ],
   [
    9,
    "battle_8099_s2_1-02"
   ],
   [
    12,
    "battle_8099_s1_1-06"
   ],
   [
    12,
    "battle_8099_s5_1-01"
   ],
   [
    13,
    "battle_8099_s5_1-02"
   ],
   [
    14,
    "battle_8099_s4_1-01"
   ],
   [
    14,
    "battle_8099_s4_1-03"
   ],
   [
    14,
    "battle_8099_s4_1-04"
   ],
   [
    15,
    "battle_8099_s4_1-01"
   ],
   [
    15,
    "battle_8099_s4_1-03"
   ],
   [
    15,
    "battle_8099_s4_1-04"
   ],
   [
    17,
    "battle_8099_s3_1-02"
   ]
  ],
  "story_8099_MiddleFinger_Ricardo_2Appearance": [
   [
    7,
    "battle_8099_s3_1-01"
   ],
   [
    7,
    "battle_8099_s3_1-03"
   ],
   [
    8,
    "battle_8099_s3_1-05"
   ],
   [
    8,
    "battle_8099_s3_1-06"
   ],
   [
    9,
    "battle_8099_s2_1-01"
   ],
   [
    9,
    "battle_8099_s2_1-02"
   ],
   [
    10,
    "battle_8099_s1_1-06"
   ],
   [
    10,
    "battle_8099_s4_1-04"
   ],
   [
    11,
    "7SV-BV-024-1"
   ],
   [
    11,
    "7SV-BV-024-2"
   ],
   [
    11,
    "7SV-BV-024-3"
   ],
   [
    12,
    "battle_8099_s1_1-06"
   ],
   [
    12,
    "battle_8099_s5_1-01"
   ],
   [
    13,
    "battle_8099_s5_1-02"
   ],
   [
    14,
    "battle_8099_s4_1-01"
   ],
   [
    14,
    "battle_8099_s4_1-03"
   ],
   [
    14,
    "battle_8099_s4_1-04"
   ],
   [
    15,
    "battle_8099_s2_2-01"
   ],
   [
    15,
    "battle_8099_s2_2-02"
   ],
   [
    15,
    "battle_8099_s4_1-01"
   ],
   [
    16,
    "battle_8099_s2_2-01"
   ],
   [
    16,
    "battle_8099_s2_2-02"
   ],
   [
    16,
    "battle_8099_s4_1-01"
   ]
  ],
  "story_8105_AhabAppearance": [
   [
    7,
    "battle_s1_8105_1"
   ],
   [
    7,
    "battle_s1_8105_2"
   ],
   [
    8,
    "battle_s2_8105_1"
   ],
   [
    8,
    "battle_s2_8105_2"
   ],
   [
    9,
    "battle_s2_8105_2-01"
   ],
   [
    9,
    "battle_s3_8105_1-01"
   ],
   [
    10,
    "battle_s1_8105_2"
   ],
   [
    10,
    "battle_s1_8105_6"
   ],
   [
    10,
    "battle_s3_8105_3-01"
   ],
   [
    11,
    "battle_s3_8105_2-01"
   ],
   [
    11,
    "battle_s3_8105_3-01"
   ],
   [
    17,
    "battle_s1_8105_4"
   ],
   [
    17,
    "battle_s1_8105_5"
   ]
  ],
  "story_8106_Ahab_AwakenAppearance": [
   [
    7,
    "battle_s1_8106_1"
   ],
   [
    7,
    "battle_s1_8106_1-02"
   ],
   [
    8,
    "battle_s1_8106_2"
   ],
   [
    8,
    "battle_s1_8106_2-02"
   ],
   [
    9,
    "battle_s2_8106_2"
   ],
   [
    10,
    "battle_c_8106_1"
   ],
   [
    11,
    "battle_s3_8106_2"
   ],
   [
    11,
    "battle_s3_8106_2-01"
   ],
   [
    12,
    "battle_s3_8106_2-01"
   ],
   [
    13,
    "battle_c_8106_2"
   ],
   [
    14,
    "battle_s4_8106_2"
   ],
   [
    14,
    "battle_s4_8106_2-01"
   ],
   [
    15,
    "battle_c_8106_3"
   ],
   [
    17,
    "battle_s3_8106_2-02"
   ],
   [
    17,
    "battle_s4_8106_1-02"
   ],
   [
    17,
    "battle_s5_8106_2-01"
   ]
  ],
  "story_8113_SantaOgreAppearance": [
   [
    7,
    "5SV-004-03_01"
   ],
   [
    7,
    "5SV-004-03_04"
   ],
   [
    8,
    "5SV-004-03_01-01"
   ],
   [
    8,
    "5SV-004-03_02-03"
   ],
   [
    8,
    "5SV-004-03_03-03"
   ],
   [
    9,
    "5SV-001"
   ],
   [
    17,
    "5SV-004-03_02-01"
   ],
   [
    17,
    "5SV-004-03_02-02"
   ]
  ],
  "story_8153_KimSatGat_ErodeAppearance": [
   [
    7,
    "5SV-011-01_03"
   ],
   [
    7,
    "5SV-011-02_01"
   ],
   [
    8,
    "5SV-011-01_02"
   ],
   [
    8,
    "5SV-011-02_01"
   ],
   [
    9,
    "5SV-011-02_03"
   ],
   [
    10,
    "5SV-011-02_03"
   ],
   [
    10,
    "5SV-011-02_04"
   ],
   [
    11,
    "5SV-007"
   ],
   [
    11,
    "5SV-011_01"
   ]
  ],
  "story_8164_MaouHeathclif_DeadRabbitsAppearance": [
   [
    8,
    "battle_s1_8173_1-9"
   ],
   [
    9,
    "battle_s1_8173_1-00"
   ],
   [
    9,
    "battle_s1_8173_1-2"
   ],
   [
    9,
    "battle_s1_8173_2-2"
   ],
   [
    10,
    "battle_s1_8173_1-00"
   ],
   [
    10,
    "battle_s1_8173_2-1"
   ],
   [
    11,
    "battle_s1_8173_1-01"
   ],
   [
    11,
    "battle_s1_8173_2-4"
   ],
   [
    17,
    "battle_p_8173_1-01"
   ]
  ],
  "story_8172_MaouHeathclif_MainAppearance": [
   [
    7,
    "battle_s1_8173_1-3"
   ],
   [
    8,
    "battle_s1_8173_1-8"
   ],
   [
    8,
    "battle_s1_8173_2"
   ],
   [
    9,
    "battle_s1_8173_1-00"
   ],
   [
    9,
    "battle_s1_8173_2-2"
   ],
   [
    9,
    "battle_s1_8173_2-4"
   ],
   [
    10,
    "battle_s2_8173_3"
   ],
   [
    11,
    "battle_s2_8173_3-02"
   ],
   [
    11,
    "battle_s2_8173_3-08"
   ],
   [
    11,
    "battle_s4_8173_1-01"
   ],
   [
    12,
    "battle_s4_8173_1"
   ],
   [
    17,
    "battle_s1_8173_2-2"
   ]
  ],
  "story_8173_MaouHeathclif_Main2Appearance": [
   [
    7,
    "battle_s1_8173_1-3"
   ],
   [
    8,
    "battle_s1_8173_1-00"
   ],
   [
    8,
    "battle_s1_8173_2-2"
   ],
   [
    8,
    "battle_s1_8173_2-4"
   ],
   [
    9,
    "battle_s1_8173_1-00"
   ],
   [
    10,
    "battle_s4_8173_1-03"
   ],
   [
    11,
    "battle_s2_8173_3"
   ],
   [
    11,
    "battle_s2_8173_3-08"
   ],
   [
    11,
    "battle_s4_8173_1-01"
   ],
   [
    12,
    "battle_s1_8173_1-00"
   ],
   [
    12,
    "battle_s4_8173_1-03"
   ],
   [
    13,
    "battle_s2_8173_3-02"
   ],
   [
    13,
    "battle_s2_8173_3-08"
   ],
   [
    13,
    "battle_s4_8173_1"
   ],
   [
    14,
    "battle_s4_8173_1"
   ],
   [
    15,
    "battle_s4_8173_1-04"
   ],
   [
    15,
    "battle_s5_8173_1-01"
   ],
   [
    17,
    "battle_s1_8173_2-2"
   ]
  ],
  "story_8173_MaouHeathclif_RideAppearance": [
   [
    7,
    "battle_s1_8173_1-3"
   ],
   [
    8,
    "battle_s1_8173_1-00"
   ],
   [
    8,
    "battle_s1_8173_2-2"
   ],
   [
    8,
    "battle_s1_8173_2-4"
   ],
   [
    9,
    "battle_s1_8173_1-00"
   ],
   [
    10,
    "battle_s4_8173_1-03"
   ],
   [
    11,
    "battle_s2_8173_3"
   ],
   [
    11,
    "battle_s2_8173_3-08"
   ],
   [
    11,
    "battle_s4_8173_1-01"
   ],
   [
    12,
    "battle_s1_8173_1-00"
   ],
   [
    12,
    "battle_s4_8173_1-03"
   ],
   [
    13,
    "battle_s2_8173_3-02"
   ],
   [
    13,
    "battle_s2_8173_3-08"
   ],
   [
    13,
    "battle_s4_8173_1"
   ],
   [
    14,
    "battle_s4_8173_1"
   ],
   [
    15,
    "battle_s4_8173_1-04"
   ],
   [
    15,
    "battle_s5_8173_1-01"
   ],
   [
    17,
    "battle_s1_8173_2-2"
   ]
  ],
  "story_8174_CathyAppearance": [
   [
    7,
    "battle_special_8175_3-01"
   ],
   [
    8,
    "battle_special_8175_3-02"
   ],
   [
    9,
    "battle_special_8175_3-03"
   ]
  ],
  "story_8277_TimeGolemAppearance": [
   [
    7,
    "6SV-001_3-02"
   ],
   [
    7,
    "6SV-002_1-01"
   ],
   [
    8,
    "6SV-002_2"
   ],
   [
    8,
    "6SV-002_4-01"
   ],
   [
    9,
    "6SV-002_3"
   ],
   [
    9,
    "6SV-002_4-01"
   ],
   [
    9,
    "6SV-002_4-02"
   ],
   [
    10,
    "6SV-001_3-01"
   ],
   [
    10,
    "6SV-001_3-02"
   ],
   [
    12,
    "6SV-001_3-02"
   ],
   [
    17,
    "6SV-001_3-01"
   ],
   [
    17,
    "6SV-001_3-02"
   ]
  ],
  "story_8278_TimeGolemAppearance": [
   [
    7,
    "6SV-002_1-01"
   ],
   [
    8,
    "6SV-002_2"
   ],
   [
    8,
    "6SV-002_4-01"
   ],
   [
    8,
    "6SV-002_4-02"
   ],
   [
    9,
    "6SV-002_3"
   ],
   [
    9,
    "6SV-002_4-01"
   ],
   [
    10,
    "6SV-001_3-01"
   ],
   [
    10,
    "6SV-001_3-02"
   ],
   [
    11,
    "6SV-002_4-01"
   ],
   [
    11,
    "6SV-002_4-02"
   ],
   [
    11,
    "6SV-007"
   ],
   [
    12,
    "6SV-001_3-02"
   ],
   [
    17,
    "6SV-001_3-01"
   ],
   [
    17,
    "6SV-001_3-02"
   ]
  ],
  "story_8350_CassetteAppearance": [
   [
    7,
    "6SV-BR-A-001"
   ],
   [
    8,
    "6SV-BR-A-001-02"
   ],
   [
    9,
    "6SV-010-001"
   ],
   [
    9,
    "6SV-BR-A-001-03"
   ],
   [
    10,
    "6SV-010-002"
   ],
   [
    10,
    "6SV-BR-A-001-04"
   ],
   [
    10,
    "6SV-BR-A-002"
   ],
   [
    11,
    "6SV-010-003-01"
   ],
   [
    12,
    "6SV-013-002"
   ],
   [
    13,
    "6SV-013-001"
   ],
   [
    14,
    "6SV-013-002"
   ],
   [
    14,
    "6SV-BR-A-001-02"
   ],
   [
    14,
    "6SV-BR-A-002-01"
   ],
   [
    14,
    "6SV-BR-A-002-02"
   ],
   [
    17,
    "6SV-BR-A-002-02"
   ],
   [
    17,
    "6SV-BR-A-002-03"
   ],
   [
    17,
    "6SV-BR-A-002-04"
   ]
  ],
  "story_8372_Barber_NicoleAppearance": [
   [
    7,
    "7SV-037-01"
   ],
   [
    8,
    "7SV-037-01-01"
   ],
   [
    8,
    "7SV-037-01-03"
   ],
   [
    9,
    "7SV-037-02"
   ],
   [
    9,
    "7SV-037-02-01"
   ],
   [
    9,
    "7SV-037-02-03"
   ],
   [
    10,
    "7SV-037-03-02"
   ],
   [
    10,
    "7SV-037-04-01"
   ],
   [
    10,
    "7SV-037-04-02"
   ],
   [
    12,
    "7SV-037-03"
   ],
   [
    12,
    "7SV-037-03-01"
   ],
   [
    13,
    "7SV-037-05"
   ],
   [
    17,
    "7SV-037-01-02"
   ]
  ],
  "story_8380_SanchoAppearance": [
   [
    7,
    "7SV-054-01-01"
   ],
   [
    7,
    "7SV-054-03"
   ],
   [
    8,
    "7SV-054-01-03"
   ],
   [
    8,
    "7SV-054-02"
   ],
   [
    9,
    "7SV-054-02-02"
   ],
   [
    10,
    "7SV-053-03"
   ],
   [
    11,
    "7SV-050-01"
   ],
   [
    11,
    "7SV-050-03"
   ],
   [
    12,
    "7SV-050-02"
   ],
   [
    12,
    "7SV-051-01"
   ],
   [
    13,
    "7SV-055-01-02"
   ],
   [
    14,
    "7SV-053-01"
   ],
   [
    14,
    "7SV-053-04"
   ],
   [
    15,
    "7SV-051-02-01"
   ],
   [
    15,
    "7SV-054-04-01"
   ],
   [
    16,
    "7SV-055-03-03"
   ],
   [
    24,
    "7SV-055-03-02"
   ]
  ],
  "story_8381_Dulcinea_BossAppearance": [
   [
    7,
    "7SV-047-02"
   ],
   [
    8,
    "7SV-047-01-02"
   ],
   [
    9,
    "7SV-047-01-03"
   ],
   [
    9,
    "7SV-047-03-01"
   ],
   [
    10,
    "7SV-047-03"
   ],
   [
    10,
    "7SV-048-01"
   ],
   [
    11,
    "7SV-048-02"
   ],
   [
    12,
    "7SV-047-03-03"
   ],
   [
    14,
    "7SV-042"
   ],
   [
    14,
    "7SV-048-03"
   ],
   [
    15,
    "7SV-048"
   ]
  ],
  "story_8410_RealDon_2pAppearance": [
   [
    7,
    "7SV-068-02"
   ],
   [
    7,
    "7SV-072-01"
   ],
   [
    8,
    "7SV-068-06"
   ],
   [
    8,
    "7SV-068-07"
   ],
   [
    9,
    "7SV-068-01"
   ],
   [
    9,
    "7SV-072-05"
   ],
   [
    9,
    "7SV-072-07"
   ],
   [
    10,
    "7SV-068-01"
   ],
   [
    10,
    "7SV-068-06"
   ],
   [
    11,
    "7SV-068-06"
   ],
   [
    11,
    "7SV-072"
   ],
   [
    11,
    "7SV-072-02"
   ],
   [
    11,
    "7SV-072-04"
   ],
   [
    11,
    "7SV-072-05"
   ],
   [
    12,
    "7SV-068-02"
   ],
   [
    12,
    "7SV-072-02"
   ],
   [
    13,
    "7SV-068-06"
   ],
   [
    13,
    "7SV-072-05"
   ],
   [
    13,
    "7SV-072-07"
   ],
   [
    14,
    "7SV-068-07"
   ],
   [
    15,
    "7SV-068-02"
   ],
   [
    15,
    "7SV-068-07"
   ],
   [
    16,
    "7SV-072-01"
   ],
   [
    16,
    "7SV-072-02"
   ],
   [
    16,
    "7SV-072-03"
   ],
   [
    16,
    "7SV-072-04"
   ],
   [
    16,
    "7SV-072-05"
   ],
   [
    16,
    "7SV-072-07"
   ],
   [
    24,
    "7SV-068-06"
   ],
   [
    24,
    "7SV-072-02"
   ],
   [
    24,
    "7SV-072-04"
   ],
   [
    24,
    "7SV-072-05"
   ],
   [
    25,
    "7SV-068"
   ],
   [
    25,
    "7SV-068-02"
   ],
   [
    25,
    "7SV-072-02"
   ],
   [
    25,
    "7SV-072-03"
   ]
  ],
  "story_8582_Ahab_Awaken_MirrorAppearance": [
   [
    1,
    "battle_selection2_8105_1-01"
   ],
   [
    7,
    "battle_s1_8106_1"
   ],
   [
    7,
    "battle_s1_8106_1-02"
   ],
   [
    8,
    "battle_s1_8106_2"
   ],
   [
    8,
    "battle_s1_8106_2-02"
   ],
   [
    9,
    "battle_s2_8106_2"
   ],
   [
    10,
    "battle_c_8106_1"
   ],
   [
    11,
    "battle_s3_8106_2"
   ],
   [
    11,
    "battle_s3_8106_2-01"
   ],
   [
    12,
    "battle_s3_8106_2-01"
   ],
   [
    13,
    "battle_c_8106_2"
   ],
   [
    14,
    "battle_s4_8106_2"
   ],
   [
    14,
    "battle_s4_8106_2-01"
   ],
   [
    15,
    "battle_c_8106_3"
   ],
   [
    17,
    "battle_s3_8106_2-02"
   ],
   [
    17,
    "battle_s4_8106_1-02"
   ],
   [
    17,
    "battle_s5_8106_2-01"
   ]
  ],
  "story_8999_VergiliusKkomiAppearance": [
   [
    7,
    "special_vergil_s2-1_1-02"
   ],
   [
    8,
    "special_vergil_s2-04"
   ],
   [
    8,
    "special_vergil_s2-1_2-02"
   ],
   [
    9,
    "special_vergil_s2-1_1-04"
   ],
   [
    10,
    "special_vergil_s3"
   ],
   [
    12,
    "special_vergil_s4-01"
   ]
  ],
  "story_90187_Sweepers_AAppearance": [
   [
    8,
    "7SV-BV-032"
   ],
   [
    9,
    "7SV-BV-033"
   ]
  ],
  "story_90188_Sweepers_BAppearance": [
   [
    7,
    "7SV-BV-034-01"
   ],
   [
    8,
    "7SV-BV-035-01"
   ],
   [
    9,
    "7SV-BV-036-01"
   ]
  ],
  "story_90189_Sweepers_CAppearance": [
   [
    7,
    "7SV-BV-034-02"
   ],
   [
    8,
    "7SV-BV-035-02"
   ],
   [
    9,
    "7SV-BV-036-02"
   ]
  ],
  "story_90190_Sweepers_DAppearance": [
   [
    7,
    "7SV-BV-031-01"
   ],
   [
    8,
    "7SV-BV-032-01"
   ]
  ],
  "story_91018_CyborgFixer_Blood_SwordAppearance": [
   [
    7,
    "6SV-017_1-02"
   ],
   [
    8,
    "6SV-017_1-04"
   ],
   [
    8,
    "6SV-017_1-05"
   ],
   [
    8,
    "6SV-017_1-07"
   ],
   [
    9,
    "6SV-017_1"
   ],
   [
    9,
    "6SV-017_2-02"
   ],
   [
    10,
    "6SV-017_1-04"
   ],
   [
    10,
    "6SV-017_1-05"
   ],
   [
    11,
    "6SV-017_1-06"
   ],
   [
    11,
    "6SV-017_1-08"
   ],
   [
    11,
    "6SV-017_2"
   ],
   [
    17,
    "6SV-017_1-08"
   ]
  ],
  "story_91020_MiddleFinger_MiddleBroAppearance": [
   [
    7,
    "7SV-BV-027-1"
   ],
   [
    8,
    "7SV-BV-027-2_1-01"
   ],
   [
    8,
    "7SV-BV-027-2_2-02"
   ],
   [
    9,
    "7SV-BV-027-3_1-02"
   ],
   [
    9,
    "7SV-BV-027-3_2-03"
   ],
   [
    9,
    "7SV-BV-028_3"
   ],
   [
    10,
    "7SV-BV-029_1"
   ],
   [
    10,
    "7SV-BV-029_2"
   ],
   [
    10,
    "7SV-BV-029_3"
   ],
   [
    11,
    "7SV-BV-027-3_2-05"
   ],
   [
    11,
    "7SV-BV-027-3_3-01"
   ],
   [
    17,
    "7SV-BV-027-3_1-02"
   ],
   [
    17,
    "7SV-BV-027-3_1-03"
   ],
   [
    17,
    "7SV-BV-027-3_2-03"
   ]
  ],
  "story_91026_Sinclair_Base_TrainingAppearance": [
   [
    7,
    "special_10_s2_1-01"
   ],
   [
    8,
    "special_10_s2_1-02"
   ],
   [
    8,
    "special_10_s2_2"
   ],
   [
    8,
    "special_10_s2_2-01"
   ],
   [
    9,
    "battle_s3_11001_1_2"
   ],
   [
    9,
    "special_10_s2_3"
   ],
   [
    10,
    "battle_s3_11001_1_2"
   ],
   [
    10,
    "special_10_s2_1-02"
   ],
   [
    10,
    "special_10_s2_2"
   ],
   [
    10,
    "special_10_s2_2-01"
   ],
   [
    10,
    "special_10_s2_3"
   ]
  ],
  "story_91063_Pin_AAppearance": [
   [
    9,
    "10SV-100-01"
   ]
  ],
  "story_91064_Pin_BAppearance": [
   [
    9,
    "10SV-100"
   ],
   [
    9,
    "10SV-100-01"
   ],
   [
    9,
    "10SV-100-02"
   ]
  ],
  "story_9999_VergiliusAppearance": [
   [
    7,
    "9SV-BAT10-BR5-1"
   ],
   [
    8,
    "9SV-BAT10-BR11-1"
   ],
   [
    9,
    "9SV-BAT10-BR1-1"
   ],
   [
    9,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT10-BR1-1"
   ],
   [
    10,
    "9SV-BAT10-BR2-2-02"
   ],
   [
    11,
    "9SV-BAT10-BR11-1"
   ],
   [
    11,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    11,
    "9SV-BAT10-BR2-2-03"
   ],
   [
    17,
    "9SV-BAT10-BR1-1"
   ],
   [
    17,
    "9SV-BAT10-BR5-1"
   ]
  ],
  "story_9999_Vergilius_EgoAppearance": [
   [
    7,
    "9SV-BAT10-BR11-1-01"
   ],
   [
    7,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    8,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    9,
    "9SV-BAT10-BR1-1"
   ],
   [
    9,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    10,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    10,
    "9SV-BAT10-BR4-2-02"
   ],
   [
    10,
    "9SV-BAT10-BR5-1"
   ],
   [
    11,
    "9SV-BAT10-BR11-1-02"
   ],
   [
    11,
    "9SV-BAT10-BR2-2-01"
   ],
   [
    11,
    "9SV-BAT10-BR4-2-04"
   ],
   [
    11,
    "9SV-BAT10-BR4-3-04"
   ],
   [
    11,
    "9SV-BAT10-BR9-2"
   ],
   [
    17,
    "9SV-BAT10-BR11-1-01"
   ],
   [
    17,
    "9SV-BAT10-BR11-1-03"
   ],
   [
    17,
    "9SV-BAT10-BR5-1"
   ]
  ],
  "story_Fools_10101_YiSang_BaseAppearance": [
   [
    7,
    "special_01_s2_1-04"
   ],
   [
    8,
    "special_01_s2_1-02"
   ],
   [
    8,
    "special_01_s2_2-01"
   ],
   [
    9,
    "special_01_s3_1-02"
   ],
   [
    9,
    "special_01_s3_2-01"
   ],
   [
    9,
    "special_01_s3_3-01"
   ],
   [
    9,
    "special_01_s3_4"
   ]
  ],
  "story_Fools_10201_Faust_BaseAppearance": [
   [
    7,
    "special_02_s2_2"
   ],
   [
    8,
    "special_02_s2_2-02"
   ],
   [
    9,
    "special_02_s2_2-01"
   ],
   [
    9,
    "special_02_s3-01"
   ]
  ],
  "story_Fools_10301_Donquixote_BaseAppearance": [
   [
    7,
    "special_03_s2"
   ],
   [
    8,
    "special_03_s2-01"
   ],
   [
    9,
    "special_03_s2-03"
   ],
   [
    9,
    "special_03_s3_1"
   ],
   [
    9,
    "special_03_s3_1-01"
   ],
   [
    9,
    "special_03_s3_2"
   ]
  ],
  "story_Fools_10401_Ryoshu_BaseAppearance": [
   [
    7,
    "special_04_s3_2-01"
   ],
   [
    8,
    "special_04_s2_1"
   ],
   [
    8,
    "special_04_s3_2-02"
   ],
   [
    8,
    "special_04_s3_2-05"
   ],
   [
    9,
    "special_04_s3_1"
   ],
   [
    9,
    "special_04_s3_2-04"
   ],
   [
    9,
    "special_04_s3_2-06"
   ],
   [
    9,
    "special_04_s3_2-08"
   ]
  ],
  "story_Fools_10501_Meursault_BaseAppearance": [
   [
    7,
    "special_05_s2"
   ],
   [
    7,
    "special_05_s2-01"
   ],
   [
    8,
    "special_05_s2-07"
   ],
   [
    8,
    "special_05_s3-06"
   ],
   [
    9,
    "special_05_s3"
   ],
   [
    9,
    "special_05_s3-00"
   ],
   [
    9,
    "special_05_s3-01"
   ],
   [
    9,
    "special_05_s3-04"
   ]
  ],
  "story_Fools_10601_Honglu_BaseAppearance": [
   [
    7,
    "special_06_s2_1"
   ],
   [
    8,
    "special_06_s2_2"
   ],
   [
    8,
    "special_06_s3_1-01"
   ],
   [
    9,
    "special_06_s3_2"
   ],
   [
    9,
    "special_06_s3_2-01"
   ],
   [
    9,
    "special_06_s3_3"
   ]
  ],
  "story_Fools_10701_Heathclif_BaseAppearance": [
   [
    7,
    "special_07_s2_1-05"
   ],
   [
    8,
    "special_07_s2_1-03"
   ],
   [
    8,
    "special_07_s2_1-06"
   ],
   [
    9,
    "special_07_s3_2"
   ],
   [
    9,
    "special_07_s3_2-02"
   ],
   [
    9,
    "special_07_s3_3"
   ],
   [
    9,
    "special_07_s3_4"
   ]
  ],
  "story_Fools_10801_Ishmael_BaseAppearance": [
   [
    7,
    "special_08_s3_2"
   ],
   [
    8,
    "special_08_s2-04"
   ],
   [
    9,
    "special_08_s2-02"
   ],
   [
    9,
    "special_08_s3_2"
   ],
   [
    9,
    "special_08_s3_3"
   ]
  ],
  "story_Fools_10901_Rodion_BaseAppearance": [
   [
    7,
    "special_09_s2_1"
   ],
   [
    8,
    "special_09_s2_1-01"
   ],
   [
    8,
    "special_09_s2_2"
   ],
   [
    9,
    "special_09_s3_1"
   ],
   [
    9,
    "special_09_s3_2"
   ],
   [
    9,
    "special_09_s3_2-02"
   ],
   [
    9,
    "special_09_s3_3"
   ],
   [
    9,
    "special_09_s3_4-01"
   ]
  ],
  "story_Fools_11001_Sinclair_BaseAppearance": [
   [
    7,
    "special_10_s2_1-01"
   ],
   [
    8,
    "special_10_s2_1-02"
   ],
   [
    8,
    "special_10_s2_2"
   ],
   [
    8,
    "special_10_s2_2-01"
   ],
   [
    9,
    "special_10_s2_3"
   ],
   [
    9,
    "special_10_s3-01"
   ]
  ],
  "story_Fools_11101_Outis_BaseAppearance": [
   [
    7,
    "special_11_s2_1-01"
   ],
   [
    7,
    "special_11_s2_2"
   ],
   [
    7,
    "special_11_s2_2-01"
   ],
   [
    8,
    "special_11_s2_1-02"
   ],
   [
    8,
    "special_11_s2_2-03"
   ],
   [
    9,
    "special_11_s3_1"
   ],
   [
    9,
    "special_11_s3_2"
   ],
   [
    9,
    "special_11_s3_3"
   ]
  ],
  "story_Fools_11201_Gregor_BaseAppearance": [
   [
    7,
    "special_12_s2"
   ],
   [
    8,
    "special_12_s2-01"
   ],
   [
    8,
    "special_12_s2-02"
   ],
   [
    9,
    "special_12_s3_1"
   ],
   [
    9,
    "special_12_s3_2"
   ],
   [
    9,
    "special_12_s3_3"
   ]
  ],
  "story_Fools_9999_VergiliusAppearance": [
   [
    7,
    "special_vergil_s2-1_1-02"
   ],
   [
    8,
    "special_vergil_s2-04"
   ],
   [
    8,
    "special_vergil_s2-1_2-02"
   ],
   [
    9,
    "special_vergil_s2-1_1-04"
   ],
   [
    10,
    "special_vergil_s3"
   ]
  ]
 },
 "pins": {
  "Master.assets.bank": "51c3b9c3ec3295f302379bec5e2df927dbd9dfed71767ef12ef86df9ce8f3c2b",
  "Master.bank": "af5536244c83759f6d5d5f58b6508b062879197069b9bd9329a3a681e96c1d97",
  "Master.strings.bank": "8c85a70719c13d765ecdf6b960cd3b6bbed2a9a3bf7d8012762a415c934fed06",
  "Voice_Default_0.assets.bank": "c354be429ac6f326214d3cdba1dad3d8f3a5a3358306575b610ae795f947b0e6",
  "Voice_Default_0.bank": "aefaa839354a06e83bd6759e37b76d1a1c07eb8cca7a59182738bb9af7431f67",
  "Voice_Default_S3_2.assets.bank": "c0254c6a401b401493616d3daa5d1863983d1e9ba175ae582f7fa16997136ec0",
  "Voice_Default_S3_2.bank": "7655678787565f729f02925e25032f6e897dd94e09c3a1b508bcb88e60e86d32",
  "Voice_Default_S3_3.assets.bank": "9ad67050ee25079d1a0f5553b5f2f183fdd462c21287a55f280ee49a64b1ff9b",
  "Voice_Default_S3_3.bank": "c983758b2fbf5594ab557356749c7d6c1ced4fcf50d8ef8bd089c415edc108f5",
  "Voice_Default_S3_4.assets.bank": "f3bf3b4641ca66b0bd78d3f23e4f0ecd049c5c651132292951249e8a13c42b65",
  "Voice_Default_S3_4.bank": "01f41e66503a1fa4dcded124a8461f4c7539af952937fb99e58105838b23b24a",
  "Voice_Default_S4_2.assets.bank": "4703a6b6f2d9cd0ef6e4d4a313f2720394438f1a0232c0f59ebbb54b0e8d1c71",
  "Voice_Default_S4_2.bank": "b8d131787826299c4a66815ec97f83937ef24195a0cc4ec544fed93312c21ac9",
  "Voice_Default_S4_3.assets.bank": "e876373f172cf495590a91f33431e06da200f86d9bc50ef53c8f131962020223",
  "Voice_Default_S4_3.bank": "103a678d96184553ef0b2444f4e444fecc3042794542ec14149b91cdef9088d6",
  "Voice_Default_S4_4.assets.bank": "0b9e0f6e39a6a0919ea0a983462330a895ecf1f3ba6e22b6d8ee4bfc62cce256",
  "Voice_Default_S4_4.bank": "81ddb835bf0e92c9e59782bcbe69bbdef06c717050c585ccfd80065a705b723e",
  "Voice_Default_S5_1.assets.bank": "66ca588a2b57ada1624dd0a886a375e7efba90864725e1af8a77addfb876f19d",
  "Voice_Default_S5_1.bank": "763a3c088cab79a87eb2d2cea22e1444328bd463ac232e2f8cd26b263742de5a",
  "Voice_Default_S5_2.assets.bank": "25c30b24508dec8b471efd700922e7c88b0c0313806ab16968b6365a14fe429d",
  "Voice_Default_S5_2.bank": "1295487b6f48e773889bc00390df21cd1408f7695ba2403dadbd8be81d83f814",
  "Voice_Default_S5_3.assets.bank": "8b878c17aa162c7ce91593381b21a23172d17c7f129f7972598a1acf56b0b580",
  "Voice_Default_S5_3.bank": "3076bb58686b7a92301be8ee336afce1db637f53b3fcd33e72f5b3ea37636cb6",
  "Voice_Default_S5_4.assets.bank": "afb3f4c1c9cd9708158259b107c559d0ea4c320898acdce4043ea14e1621d094",
  "Voice_Default_S5_4.bank": "8be19d27167004d290e314223297c8ce94a13b54f080ae5363d1339c2d82d00b",
  "Voice_Default_S6_2.assets.bank": "f54d69a17a5ea1f0ec70fa16b0f355e9a66e039b595bc99379384476a59c9fc3",
  "Voice_Default_S6_2.bank": "0129a1d3515791232e931888b0fdd1d1c655c359c89156583120e89d3e4aeb0c",
  "Voice_Default_S6_3.assets.bank": "43c2e7da5c899ddf1278f84d77b90debd8e4cb660dd886a90cf2664de408c55e",
  "Voice_Default_S6_3.bank": "568322019a49989aa720570d0f7fef15e722de00688a42db1571a18cce867e23",
  "Voice_Default_S6_4.assets.bank": "a75f8fbc672bc4274f6f8c9fbce4a2960d67294babd67e84366d46b31822e6cf",
  "Voice_Default_S6_4.bank": "870b87cd415b7f001fc3b22b0c317bc84b58033f46999e7576a667e4ec98f167",
  "Voice_Default_S7_1.assets.bank": "4eb4b95a3aed317e40bad4d6ab0e83ceb90420a494a666120a9a284957c0b5e4",
  "Voice_Default_S7_1.bank": "bd4aa271818998a1de1f65b07691de2b91aef5d999e0a248494bbf1981ae35cb",
  "Voice_Default_S7_2.assets.bank": "b8833931ed51dedb82c59ad8fc4c11396fa03283994fa434c87f427f51fdd7c7",
  "Voice_Default_S7_2.bank": "d6c48756b4ff3f7eee69d7fd713da915d1bc9059b291ceba69f85f0626c7e8c9",
  "Voice_Default_S7_3.assets.bank": "3ca5760daa5351dab136cb7ed45b56a4a46851c29c622e98b77290ef0b324fd2",
  "Voice_Default_S7_3.bank": "c7aa5f302bf324ac6fadbe6307e27992ef10cefdf3e84204498a71c960d82f6a",
  "Voice_Default_S7_4.assets.bank": "b9e91a52deb812e6f0a226584585eb4b936e9e2ed192072de8c97c0beaa83bc4",
  "Voice_Default_S7_4.bank": "23a6f6fa74efe15c41ef9a5d8c1ad1c5e99b4ec448f3064b5f0c04753c92938c",
  "Voice_Default_S8_1.assets.bank": "abdcd10b0ce77db499ee426f0b2cd412b7954b7c4ba4ce9a50ea7db645314393",
  "Voice_Default_S8_1.bank": "be9e3168c4c5ad8f52e1b5561d39d8a65954d729db89098823e8bce61f6b30e4",
  "Voice_Default_S8_2.assets.bank": "4f9066d6d302f653de1db0f3302419b6cc4ccc71d018aef812f77c9e8942453e",
  "Voice_Default_S8_2.bank": "2a95c12bd015d97e3cce3123ec1ec9eb1466c0abaabeb8743547328da450396f",
  "Voice_Default_S8_3.assets.bank": "8d3bd7699977865e3b3aa4720192ee4a312307097ce1cb5c8afcc09f2b867c10",
  "Voice_Default_S8_3.bank": "92233e73d0d0306c8655479f2b9b551585117bfa12b99e5e4fc9caaff854f960",
  "Voice_Default_S8_4.assets.bank": "f87ed2bc355e65e013c70ceab9a14b961ab09f4622de2a7e171e75d19f77afce",
  "Voice_Default_S8_4.bank": "5626d861e5acb74ee911290dab7567e9b724b7b32f67e8dddef0dba93ad3f9cd"
 },
 "reference_only": [
  "952SV-001",
  "952SV-002",
  "952SV-004",
  "952SV-005",
  "952SV-006",
  "952SV-007",
  "952SV-101",
  "952SV-102",
  "952SV-105",
  "9SV-EVENT1-BOSS-01",
  "9SV-EVENT1-BOSS-02",
  "9SV-EVENT1-BOSS-03",
  "9SV-EVENT1-BOSS-07",
  "9SV-EVENT1-BOSS-08",
  "9SV-EVENT1-BOSS-09_BLACKBEAST"
 ]
}

_STORY_BANKS=frozenset(INDEX['banks'])
INDEX['banks'].update({
 "85SV-065_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10216_1": "Voice_Default_S7_4.bank",
 "battle_g3_10810_1-02": "Voice_Default_S4_4.bank",
 "battle_react_10310_3-4": "Voice_Default_S5_3.bank",
 "battle_react_10310_3-4-1": "Voice_Default_S5_3.bank",
 "battle_react_10310_3-5": "Voice_Default_S5_3.bank",
 "battle_react_10310_3-5-01": "Voice_Default_S5_3.bank",
 "battle_react_10310_3-5-02": "Voice_Default_S5_3.bank",
 "battle_react_10310_3-6-02": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-4": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-4-1": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-5": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-5-01": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-5-02": "Voice_Default_S5_3.bank",
 "battle_react_10310_4-6-02": "Voice_Default_S5_3.bank",
 "battle_react_10310_5-2": "Voice_Default_S5_3.bank",
 "battle_react_10310_5-2-1": "Voice_Default_S5_3.bank",
 "battle_react_10310_6-4": "Voice_Default_S5_3.bank",
 "battle_react_10310_6-4-1": "Voice_Default_S5_3.bank",
 "battle_react_10310_6-5-01": "Voice_Default_S5_3.bank",
 "battle_react_10310_6-5-03": "Voice_Default_S5_3.bank",
 "battle_react_10310_6-5-04": "Voice_Default_S5_3.bank",
 "battle_s0_10107": "Voice_Default_S3_3.bank",
 "battle_s0_10107_01": "Voice_Default_S3_3.bank",
 "battle_s0_10107_02": "Voice_Default_S3_3.bank",
 "battle_s0_10107_04": "Voice_Default_S3_3.bank",
 "battle_s0_10107_05": "Voice_Default_S3_3.bank",
 "battle_s0_10107_06": "Voice_Default_S3_3.bank",
 "battle_s0_10107_07": "Voice_Default_S3_3.bank",
 "battle_s0_10406_03": "Voice_Default_S3_1.bank",
 "battle_s0_10406_04": "Voice_Default_S3_1.bank",
 "battle_s0_10406_10": "Voice_Default_S3_1.bank",
 "battle_s0_10406_13": "Voice_Default_S3_1.bank",
 "battle_s0_10406_19": "Voice_Default_S3_1.bank",
 "battle_s0_10406_20": "Voice_Default_S3_1.bank",
 "battle_s0_11107_1": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-01": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-02": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-03": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-04": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-05": "Voice_Default_S3_4.bank",
 "battle_s0_11107_1-07": "Voice_Default_S3_4.bank",
 "battle_s1_10115_1_1": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_1-04": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_3": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s1_10115_1_3-02": "Voice_Default_S7_3.bank",
 "battle_s1_10117_1_1": "Voice_Default_S8_3.bank",
 "battle_s1_10117_1_1-03": "Voice_Default_S8_3.bank",
 "battle_s1_10117_1_2": "Voice_Default_S8_3.bank",
 "battle_s1_10117_1_2-02": "Voice_Default_S8_3.bank",
 "battle_s1_10117_1_3": "Voice_Default_S8_3.bank",
 "battle_s1_10117_1_3-02": "Voice_Default_S8_3.bank",
 "battle_s1_10216_1_1": "Voice_Default_S7_4.bank",
 "battle_s1_10216_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s1_10216_1_2": "Voice_Default_S7_4.bank",
 "battle_s1_10216_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s1_10216_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s1_10216_1_2-05": "Voice_Default_S7_4.bank",
 "battle_s1_10315_1_1": "Voice_Default_S8_3.bank",
 "battle_s1_10315_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s1_10315_1_1-02": "Voice_Default_S8_3.bank",
 "battle_s1_10315_1_1-03": "Voice_Default_S8_3.bank",
 "battle_s1_10315_1_2": "Voice_Default_S8_3.bank",
 "battle_s1_10416_1_2": "Voice_Default_S8_1.bank",
 "battle_s1_10616_1_1": "Voice_Default_S7_4.bank",
 "battle_s1_10616_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s1_10616_1_2": "Voice_Default_S7_4.bank",
 "battle_s1_10616_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s1_10717_1_1": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_1-02": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_1-03": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_2": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_2-02": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_3": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_3-01": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_3-02": "Voice_Default_S8_3.bank",
 "battle_s1_10717_1_3-04": "Voice_Default_S8_3.bank",
 "battle_s1_10814_1_1": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_1-04": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_1-05": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_4-01": "Voice_Default_S7_3.bank",
 "battle_s1_10814_1_4-03": "Voice_Default_S7_3.bank",
 "battle_s1_10816_1_1": "Voice_Default_S8_1.bank",
 "battle_s1_10816_1_1-03": "Voice_Default_S8_1.bank",
 "battle_s1_10816_1_2-03": "Voice_Default_S8_1.bank",
 "battle_s1_11005_1": "Voice_Default_0.bank",
 "battle_s1_11016_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s1_11016_1_1-03": "Voice_Default_S8_3.bank",
 "battle_s1_11016_1_1-04": "Voice_Default_S8_3.bank",
 "battle_s1_11016_1_2-03": "Voice_Default_S8_3.bank",
 "battle_s1_11016_1_2-05": "Voice_Default_S8_3.bank",
 "battle_s1_11016_1_2-06": "Voice_Default_S8_3.bank",
 "battle_s1_11115_1-02": "Voice_Default_S7_4.bank",
 "battle_s1_11115_1-03": "Voice_Default_S7_4.bank",
 "battle_s1_11115_1-04": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_1-04": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s1_11216_1_3-04": "Voice_Default_S7_4.bank",
 "battle_s1_11217_1": "Voice_Default_S8_3.bank",
 "battle_s1_11217_2": "Voice_Default_S8_3.bank",
 "battle_s1_11217_3": "Voice_Default_S8_3.bank",
 "battle_s1_11217_4": "Voice_Default_S8_3.bank",
 "battle_s1_11217_5": "Voice_Default_S8_3.bank",
 "battle_s1_11217_7": "Voice_Default_S8_3.bank",
 "battle_s2,3_10105_1_1": "Voice_Default_S2_4.bank",
 "battle_s2,3_10105_1_2": "Voice_Default_S2_4.bank",
 "battle_s2,3_10105_1_2-02": "Voice_Default_S2_4.bank",
 "battle_s2,3_10105_1_2-03": "Voice_Default_S2_4.bank",
 "battle_s2,3_10105_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s2,3_11106_1_1": "Voice_Default_S3_3.bank",
 "battle_s2,3_11106_1_1-01": "Voice_Default_S3_3.bank",
 "battle_s2,3_11106_1_1-02": "Voice_Default_S3_3.bank",
 "battle_s2,3_11106_1_2-01": "Voice_Default_S3_3.bank",
 "battle_s2,3_11106_1_4-01": "Voice_Default_S3_3.bank",
 "battle_s2,3_11106_1_4-02": "Voice_Default_S3_3.bank",
 "battle_s2_10101_1_1": "Voice_Default_0.bank",
 "battle_s2_10101_1_2": "Voice_Default_0.bank",
 "battle_s2_10102_1_1": "Voice_Default_0.bank",
 "battle_s2_10102_1_2": "Voice_Default_0.bank",
 "battle_s2_10103_1_1": "Voice_Default_0.bank",
 "battle_s2_10103_1_2": "Voice_Default_0.bank",
 "battle_s2_10103_1_3": "Voice_Default_0.bank",
 "battle_s2_10104_1_1": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_1-01": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_1-02": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_1-03": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_2": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_3": "Voice_Default_S2_3.bank",
 "battle_s2_10104_1_4-02": "Voice_Default_S2_3.bank",
 "battle_s2_10106_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10106_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10106_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_10106_1_2-03": "Voice_Default_S2_4.bank",
 "battle_s2_10108_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s2_10108_1_1-05": "Voice_Default_S3_4.bank",
 "battle_s2_10108_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_10109_1_3": "Voice_Default_S4_3.bank",
 "battle_s2_10109_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s2_10109_1_3-02": "Voice_Default_S4_3.bank",
 "battle_s2_10109_1_3-03": "Voice_Default_S4_3.bank",
 "battle_s2_10110_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10110_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s2_10110_1_2": "Voice_Default_S4_4.bank",
 "battle_s2_10110_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s2_10111_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10111_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10111_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_10112_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_10113_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s2_10113_1_1-02": "Voice_Default_S6_3.bank",
 "battle_s2_10113_1_2": "Voice_Default_S6_3.bank",
 "battle_s2_10113_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s2_10114_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_4": "Voice_Default_S6_4.bank",
 "battle_s2_10114_1_4-01": "Voice_Default_S6_4.bank",
 "battle_s2_10115_1_1-03": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_1-05": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_1-06": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_3": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_3-07": "Voice_Default_S7_3.bank",
 "battle_s2_10115_1_3-08": "Voice_Default_S7_3.bank",
 "battle_s2_10116_1_2_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_1-06": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_2-03": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_2-04": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_2-05": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_3-06": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_4-04": "Voice_Default_S7_4.bank",
 "battle_s2_10116_1_2_4-06": "Voice_Default_S7_4.bank",
 "battle_s2_10117_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_10117_1_2": "Voice_Default_S8_3.bank",
 "battle_s2_10117_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_10117_1_2-02": "Voice_Default_S8_3.bank",
 "battle_s2_10117_1_3-01": "Voice_Default_S8_3.bank",
 "battle_s2_10117_1_3-03": "Voice_Default_S8_3.bank",
 "battle_s2_10201_1": "Voice_Default_0.bank",
 "battle_s2_10202_1_1": "Voice_Default_0.bank",
 "battle_s2_10202_1_2": "Voice_Default_0.bank",
 "battle_s2_10203_1_1": "Voice_Default_0.bank",
 "battle_s2_10204_1_1": "Voice_Default_0.bank",
 "battle_s2_10204_1_2": "Voice_Default_0.bank",
 "battle_s2_10204_1_3": "Voice_Default_0.bank",
 "battle_s2_10205_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10205_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10205_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_10205_1_3": "Voice_Default_S2_4.bank",
 "battle_s2_10206_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10206_1_1-03": "Voice_Default_S2_4.bank",
 "battle_s2_10206_1_1-04": "Voice_Default_S2_4.bank",
 "battle_s2_10206_1_1-07": "Voice_Default_S2_4.bank",
 "battle_s2_10207_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10207_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10207_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s2_10207_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s2_10207_1_3-03": "Voice_Default_S2_4.bank",
 "battle_s2_10208_1_1": "Voice_Default_S3_4.bank",
 "battle_s2_10208_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s2_10208_1_2": "Voice_Default_S3_4.bank",
 "battle_s2_10209_1_1_1-01": "Voice_Default_S4_2.bank",
 "battle_s2_10209_1_1_1-02": "Voice_Default_S4_2.bank",
 "battle_s2_10209_1_1_2-01": "Voice_Default_S4_2.bank",
 "battle_s2_10209_1_1_2-02": "Voice_Default_S4_2.bank",
 "battle_s2_10210_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10210_1_1-03": "Voice_Default_S4_4.bank",
 "battle_s2_10210_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s2_10211_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_10211_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10211_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_10211_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_10211_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_10211_1_3": "Voice_Default_S5_4.bank",
 "battle_s2_10212_1_1": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_1-03": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_1-05": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_1-06": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_2-01": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_2-03": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_2-04": "Voice_Default_S6_2.bank",
 "battle_s2_10212_1_2-06": "Voice_Default_S6_2.bank",
 "battle_s2_10213_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10213_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10213_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_10214_1_1": "Voice_Default_S7_1.bank",
 "battle_s2_10214_1_1-01": "Voice_Default_S7_1.bank",
 "battle_s2_10214_1_2-04": "Voice_Default_S7_1.bank",
 "battle_s2_10214_1_3-03": "Voice_Default_S7_1.bank",
 "battle_s2_10215_1_5": "Voice_Default_S7_3.bank",
 "battle_s2_10215_1_5-01": "Voice_Default_S7_3.bank",
 "battle_s2_10215_1_6-01": "Voice_Default_S7_3.bank",
 "battle_s2_10216_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10216_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10216_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_10216_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10216_1_2-04": "Voice_Default_S7_4.bank",
 "battle_s2_10301_1": "Voice_Default_0.bank",
 "battle_s2_10302_1_1": "Voice_Default_0.bank",
 "battle_s2_10302_1_2": "Voice_Default_0.bank",
 "battle_s2_10302_1_3": "Voice_Default_0.bank",
 "battle_s2_10303_1": "Voice_Default_0.bank",
 "battle_s2_10304_1_1": "Voice_Default_0.bank",
 "battle_s2_10304_1_2": "Voice_Default_0.bank",
 "battle_s2_10305_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10305_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10306_1_1": "Voice_Default_S3_2.bank",
 "battle_s2_10306_1_1-01": "Voice_Default_S3_2.bank",
 "battle_s2_10306_1_1-02": "Voice_Default_S3_2.bank",
 "battle_s2_10307_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10307_1-02": "Voice_Default_S3_4.bank",
 "battle_s2_10307_1-04": "Voice_Default_S3_4.bank",
 "battle_s2_10307_1-05": "Voice_Default_S3_4.bank",
 "battle_s2_10307_1-06": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_1-05": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_2-04": "Voice_Default_S3_4.bank",
 "battle_s2_10308_1_2-05": "Voice_Default_S3_4.bank",
 "battle_s2_10309_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10309_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s2_10309_1_3": "Voice_Default_S4_4.bank",
 "battle_s2_10309_1_4": "Voice_Default_S4_4.bank",
 "battle_s2_10309_1_4-01": "Voice_Default_S4_4.bank",
 "battle_s2_10310_1_1": "Voice_Default_S5_3.bank",
 "battle_s2_10310_1_1-01": "Voice_Default_S5_3.bank",
 "battle_s2_10310_1_2-01": "Voice_Default_S5_3.bank",
 "battle_s2_10310_1_3": "Voice_Default_S5_3.bank",
 "battle_s2_10311_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10311_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10311_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_10311_1_2-04": "Voice_Default_S5_4.bank",
 "battle_s2_10312_1_1": "Voice_Default_S6_3.bank",
 "battle_s2_10312_1_1-03": "Voice_Default_S6_3.bank",
 "battle_s2_10312_1_1-06": "Voice_Default_S6_3.bank",
 "battle_s2_10312_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s2_10312_1_3": "Voice_Default_S6_3.bank",
 "battle_s2_10313_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_1-04": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_1-05": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_2-04": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_2-05": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_10313_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10314_1_1": "Voice_Default_S7_2.bank",
 "battle_s2_10314_1_1-01": "Voice_Default_S7_2.bank",
 "battle_s2_10314_1_1-02": "Voice_Default_S7_2.bank",
 "battle_s2_10314_1_2": "Voice_Default_S7_2.bank",
 "battle_s2_10314_1_2-01": "Voice_Default_S7_2.bank",
 "battle_s2_10314_1_2-03": "Voice_Default_S7_2.bank",
 "battle_s2_10315_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s2_10315_1_3": "Voice_Default_S8_3.bank",
 "battle_s2_10316_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_10316_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s2_10316_1_2": "Voice_Default_S8_3.bank",
 "battle_s2_10316_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_10316_1_3-01": "Voice_Default_S8_3.bank",
 "battle_s2_10402_1": "Voice_Default_0.bank",
 "battle_s2_10403_1_1": "Voice_Default_0.bank",
 "battle_s2_10403_1_2": "Voice_Default_0.bank",
 "battle_s2_10404_1": "Voice_Default_0.bank",
 "battle_s2_10404_1_v": "Voice_Default_0.bank",
 "battle_s2_10407_1_1": "Voice_Default_S3_4.bank",
 "battle_s2_10407_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10407_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s2_10408_1_1_1": "Voice_Default_S4_3.bank",
 "battle_s2_10408_1_1_1-02": "Voice_Default_S4_3.bank",
 "battle_s2_10408_1_1_2-01": "Voice_Default_S4_3.bank",
 "battle_s2_10408_1_1_2-02": "Voice_Default_S4_3.bank",
 "battle_s2_10409_1_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s2_10409_1_1_3": "Voice_Default_S4_4.bank",
 "battle_s2_10409_1_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_1-02": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_2": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s2_10410_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s2_10411_1_0-01": "Voice_Default_S5_4.bank",
 "battle_s2_10411_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_10411_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_10411_1_2-0": "Voice_Default_S5_4.bank",
 "battle_s2_10411_1_2-0-03": "Voice_Default_S5_4.bank",
 "battle_s2_10411_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_10412_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_1-04": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_2-04": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10412_1_3-03": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10413_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10414_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s2_10414_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_10414_1_1-03": "Voice_Default_S7_3.bank",
 "battle_s2_10414_1_1-04": "Voice_Default_S7_3.bank",
 "battle_s2_10415_1": "Voice_Default_S7_4.bank",
 "battle_s2_10415_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10415_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10415_1-04": "Voice_Default_S7_4.bank",
 "battle_s2_10415_1-05": "Voice_Default_S7_4.bank",
 "battle_s2_10415_1-06": "Voice_Default_S7_4.bank",
 "battle_s2_10415_2": "Voice_Default_S7_4.bank",
 "battle_s2_10415_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10415_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_10415_2-03": "Voice_Default_S7_4.bank",
 "battle_s2_10415_2-05": "Voice_Default_S7_4.bank",
 "battle_s2_10416_1_1": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_1-01": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_1-03": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_2": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_2-01": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_2-02": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_3": "Voice_Default_S8_1.bank",
 "battle_s2_10416_1_3-01": "Voice_Default_S8_1.bank",
 "battle_s2_10501_1": "Voice_Default_0.bank",
 "battle_s2_10502_1_1": "Voice_Default_0.bank",
 "battle_s2_10502_1_2": "Voice_Default_0.bank",
 "battle_s2_10503_1_1": "Voice_Default_0.bank",
 "battle_s2_10503_1_2": "Voice_Default_0.bank",
 "battle_s2_10503_1_3": "Voice_Default_0.bank",
 "battle_s2_10504_1_1": "Voice_Default_0.bank",
 "battle_s2_10504_1_2": "Voice_Default_0.bank",
 "battle_s2_10505_1_1": "Voice_Default_S2_1.bank",
 "battle_s2_10506_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10506_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10506_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_10507_1-05": "Voice_Default_S3_2.bank",
 "battle_s2_10507_1-11": "Voice_Default_S3_2.bank",
 "battle_s2_10509_1_1_1-03": "Voice_Default_S4_1.bank",
 "battle_s2_10509_1_1_2-02": "Voice_Default_S4_1.bank",
 "battle_s2_10510_1_13": "Voice_Default_S4_4.bank",
 "battle_s2_10510_1_5": "Voice_Default_S4_4.bank",
 "battle_s2_10510_1_6": "Voice_Default_S4_4.bank",
 "battle_s2_10510_1_8": "Voice_Default_S4_4.bank",
 "battle_s2_10510_1_9": "Voice_Default_S4_4.bank",
 "battle_s2_10511_1_1": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_1-01": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_1-02": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_2": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_2-02": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_3": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_3-01": "Voice_Default_S5_1.bank",
 "battle_s2_10511_1_3-02": "Voice_Default_S5_1.bank",
 "battle_s2_10512_1_1-02": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_1-03": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_1-04": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_2": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_2-01": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_3-02": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_3-03": "Voice_Default_S6_3.bank",
 "battle_s2_10512_1_4-01": "Voice_Default_S6_3.bank",
 "battle_s2_10513_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10513_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_10514_1_1": "Voice_Default_S7_3.bank",
 "battle_s2_10514_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_10514_1_1-03": "Voice_Default_S7_3.bank",
 "battle_s2_10514_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s2_10515_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10515_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10515_1_1-06": "Voice_Default_S7_4.bank",
 "battle_s2_10515_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_10601_1": "Voice_Default_0.bank",
 "battle_s2_10602_1_1": "Voice_Default_0.bank",
 "battle_s2_10602_1_2": "Voice_Default_0.bank",
 "battle_s2_10603_1_1": "Voice_Default_0.bank",
 "battle_s2_10603_1_2": "Voice_Default_0.bank",
 "battle_s2_10603_1_3": "Voice_Default_0.bank",
 "battle_s2_10604_1_1": "Voice_Default_0.bank",
 "battle_s2_10604_1_2": "Voice_Default_0.bank",
 "battle_s2_10604_1_2-01": "Voice_Default_0.bank",
 "battle_s2_10605_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10605_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10606_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10606_1-02": "Voice_Default_S2_4.bank",
 "battle_s2_10606_1-04": "Voice_Default_S2_4.bank",
 "battle_s2_10607_1": "Voice_Default_S2_4.bank",
 "battle_s2_10608_1_1": "Voice_Default_S3_4.bank",
 "battle_s2_10608_1_2": "Voice_Default_S3_4.bank",
 "battle_s2_10609_1_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10609_1_1_2": "Voice_Default_S4_4.bank",
 "battle_s2_10609_1_1_3": "Voice_Default_S4_4.bank",
 "battle_s2_10609_1_1_3-02": "Voice_Default_S4_4.bank",
 "battle_s2_10610_1_1": "Voice_Default_S5_2.bank",
 "battle_s2_10610_1_1-02": "Voice_Default_S5_2.bank",
 "battle_s2_10610_1_2": "Voice_Default_S5_2.bank",
 "battle_s2_10610_1_2-02": "Voice_Default_S5_2.bank",
 "battle_s2_10610_1_2-03": "Voice_Default_S5_2.bank",
 "battle_s2_10611_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_4": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_4-01": "Voice_Default_S5_4.bank",
 "battle_s2_10611_1_4-02": "Voice_Default_S5_4.bank",
 "battle_s2_10612_1": "Voice_Default_S5_4.bank",
 "battle_s2_10612_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10612_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_10612_1-05": "Voice_Default_S5_4.bank",
 "battle_s2_10613_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_3-03": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_4": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_4-01": "Voice_Default_S6_4.bank",
 "battle_s2_10613_1_5": "Voice_Default_S6_4.bank",
 "battle_s2_10614_1_1": "Voice_Default_S7_3.bank",
 "battle_s2_10614_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s2_10614_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_10614_1_2": "Voice_Default_S7_3.bank",
 "battle_s2_10614_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s2_10614_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s2_10615_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_1-04": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s2_10615_1_3-04": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_4": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_4-01": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_4-02": "Voice_Default_S7_4.bank",
 "battle_s2_10616_1_4-03": "Voice_Default_S7_4.bank",
 "battle_s2_10617_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_1-02": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_1-03": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_1-04": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_10617_1_2-04": "Voice_Default_S8_3.bank",
 "battle_s2_10617_2_1": "Voice_Default_S8_3.bank",
 "battle_s2_10702_1_2": "Voice_Default_0.bank",
 "battle_s2_10703_1_1": "Voice_Default_0.bank",
 "battle_s2_10703_1_2": "Voice_Default_0.bank",
 "battle_s2_10704_1": "Voice_Default_0.bank",
 "battle_s2_10705_1_1": "Voice_Default_S2_2.bank",
 "battle_s2_10705_1_1-01": "Voice_Default_S2_2.bank",
 "battle_s2_10705_1_2": "Voice_Default_S2_2.bank",
 "battle_s2_10705_1_3": "Voice_Default_S2_2.bank",
 "battle_s2_10705_1_3-01": "Voice_Default_S2_2.bank",
 "battle_s2_10706_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10706_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s2_10707_1-04": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-07": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-10": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-11": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-12": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-15": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-16": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-17": "Voice_Default_S3_3.bank",
 "battle_s2_10707_1-18": "Voice_Default_S3_3.bank",
 "battle_s2_10708_1_1": "Voice_Default_S3_4.bank",
 "battle_s2_10708_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10708_1_1-04": "Voice_Default_S3_4.bank",
 "battle_s2_10708_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s2_10708_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_10708_1_2-04": "Voice_Default_S3_4.bank",
 "battle_s2_10708_2_2-01": "Voice_Default_S3_4.bank",
 "battle_s2_10708_2_3-01": "Voice_Default_S3_4.bank",
 "battle_s2_10709_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10709_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s2_10709_1_3-02": "Voice_Default_S4_4.bank",
 "battle_s2_10709_1_4-02": "Voice_Default_S4_4.bank",
 "battle_s2_10711_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_1-04": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_1-06": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_10711_1_2-05": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_10712_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_10713_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_4": "Voice_Default_S6_4.bank",
 "battle_s2_10713_1_5": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10714_1_3-03": "Voice_Default_S6_4.bank",
 "battle_s2_10715_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10715_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10715_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10715_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_10715_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10715_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_10716_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s2_10717_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_10717_1_2": "Voice_Default_S8_3.bank",
 "battle_s2_10801_1": "Voice_Default_0.bank",
 "battle_s2_10802_1_1": "Voice_Default_0.bank",
 "battle_s2_10802_1_2": "Voice_Default_0.bank",
 "battle_s2_10803_1_1": "Voice_Default_0.bank",
 "battle_s2_10803_1_2": "Voice_Default_0.bank",
 "battle_s2_10804_1": "Voice_Default_0.bank",
 "battle_s2_10805_1_1": "Voice_Default_S2_3.bank",
 "battle_s2_10805_1_2": "Voice_Default_S2_3.bank",
 "battle_s2_10806_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10806_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10807_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10807_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10807_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_10808_1_1": "Voice_Default_S3_4.bank",
 "battle_s2_10808_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10808_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s2_10808_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_10808_1_2-03": "Voice_Default_S3_4.bank",
 "battle_s2_10809_1_1_1-01": "Voice_Default_S4_3.bank",
 "battle_s2_10809_1_1_1-03": "Voice_Default_S4_3.bank",
 "battle_s2_10809_1_1_2": "Voice_Default_S4_3.bank",
 "battle_s2_10809_1_1_2-01": "Voice_Default_S4_3.bank",
 "battle_s2_10810_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10810_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s2_10810_1_1-02": "Voice_Default_S4_4.bank",
 "battle_s2_10810_1_1-04": "Voice_Default_S4_4.bank",
 "battle_s2_10810_1_1-05": "Voice_Default_S4_4.bank",
 "battle_s2_10811_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_10811_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_10811_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_10811_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_10812_1_001": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_001-01": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_001-02": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_001-03": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_001-04": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_002": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_002-01": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_002-03": "Voice_Default_S6_3.bank",
 "battle_s2_10812_1_002-04": "Voice_Default_S6_3.bank",
 "battle_s2_10813_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_1-04": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_3-03": "Voice_Default_S6_4.bank",
 "battle_s2_10813_1_3-04": "Voice_Default_S6_4.bank",
 "battle_s2_10814_1_1": "Voice_Default_S7_3.bank",
 "battle_s2_10814_1_4": "Voice_Default_S7_3.bank",
 "battle_s2_10814_1_4-01": "Voice_Default_S7_3.bank",
 "battle_s2_10815_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_1-05": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_2-05": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s2_10815_1_3-04": "Voice_Default_S7_4.bank",
 "battle_s2_10816_1_1": "Voice_Default_S8_1.bank",
 "battle_s2_10816_1_1-02": "Voice_Default_S8_1.bank",
 "battle_s2_10901_1": "Voice_Default_0.bank",
 "battle_s2_10902_1_1": "Voice_Default_0.bank",
 "battle_s2_10902_1_2": "Voice_Default_0.bank",
 "battle_s2_10903_1_1": "Voice_Default_0.bank",
 "battle_s2_10903_1_2": "Voice_Default_0.bank",
 "battle_s2_10904_1_1": "Voice_Default_0.bank",
 "battle_s2_10904_1_2": "Voice_Default_0.bank",
 "battle_s2_10905_1_1": "Voice_Default_S2_1.bank",
 "battle_s2_10905_1_2": "Voice_Default_S2_1.bank",
 "battle_s2_10905_1_3": "Voice_Default_S2_1.bank",
 "battle_s2_10906_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10906_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10906_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10906_1_3": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_1-02": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_3": "Voice_Default_S2_4.bank",
 "battle_s2_10907_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s2_10908_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_1-04": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_1-05": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_1-06": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_2_1": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_2_1-03": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_2_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_3": "Voice_Default_S3_4.bank",
 "battle_s2_10908_1_3_1": "Voice_Default_S3_4.bank",
 "battle_s2_10909_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s2_10909_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s2_10909_1_4-01": "Voice_Default_S4_4.bank",
 "battle_s2_10909_1_5": "Voice_Default_S4_4.bank",
 "battle_s2_10909_1_5-01": "Voice_Default_S4_4.bank",
 "battle_s2_10909_1_6": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_1": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_1": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_1-01": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_1-03": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_1-05": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_2-01": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_2-03": "Voice_Default_S4_4.bank",
 "battle_s2_10910_1_2_2-04": "Voice_Default_S4_4.bank",
 "battle_s2_10911_1_1-02": "Voice_Default_S5_3.bank",
 "battle_s2_10911_1_1-03": "Voice_Default_S5_3.bank",
 "battle_s2_10911_1_1-04": "Voice_Default_S5_3.bank",
 "battle_s2_10911_1_2": "Voice_Default_S5_3.bank",
 "battle_s2_10911_1_2-03": "Voice_Default_S5_3.bank",
 "battle_s2_10911_1_2-04": "Voice_Default_S5_3.bank",
 "battle_s2_10912_1_2": "Voice_Default_S6_1.bank",
 "battle_s2_10913_1_1": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_2": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_2-01": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_2-03": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_2-04": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_3": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_3-02": "Voice_Default_S6_3.bank",
 "battle_s2_10913_1_3-03": "Voice_Default_S6_3.bank",
 "battle_s2_10914_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_10914_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_10914_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_10915_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10915_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10915_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10915_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-04": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-05": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-06": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_1-08": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-04": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-05": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-06": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-07": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_2-08": "Voice_Default_S7_4.bank",
 "battle_s2_10916_1_3": "Voice_Default_S7_4.bank",
 "battle_s2_10917_1_1": "Voice_Default_S8_2.bank",
 "battle_s2_10917_1_2": "Voice_Default_S8_2.bank",
 "battle_s2_11001_1_1": "Voice_Default_0.bank",
 "battle_s2_11001_1_2": "Voice_Default_0.bank",
 "battle_s2_11002_1_1": "Voice_Default_0.bank",
 "battle_s2_11002_1_2": "Voice_Default_0.bank",
 "battle_s2_11002_1_3": "Voice_Default_0.bank",
 "battle_s2_11003_1_1": "Voice_Default_0.bank",
 "battle_s2_11003_1_2": "Voice_Default_0.bank",
 "battle_s2_11004_1_1": "Voice_Default_0.bank",
 "battle_s2_11004_1_2": "Voice_Default_0.bank",
 "battle_s2_11004_1_3": "Voice_Default_0.bank",
 "battle_s2_11004_1_4": "Voice_Default_0.bank",
 "battle_s2_11005_1_1": "Voice_Default_0.bank",
 "battle_s2_11005_1_2": "Voice_Default_0.bank",
 "battle_s2_11005_1_3": "Voice_Default_0.bank",
 "battle_s2_11005_1_4": "Voice_Default_0.bank",
 "battle_s2_11006_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_11006_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_11006_1_2-02": "Voice_Default_S2_4.bank",
 "battle_s2_11007_1": "Voice_Default_S2_4.bank",
 "battle_s2_11007_1-01": "Voice_Default_S2_4.bank",
 "battle_s2_11008_1_1": "Voice_Default_S3_3.bank",
 "battle_s2_11008_1_1-04": "Voice_Default_S3_3.bank",
 "battle_s2_11008_1_2-02": "Voice_Default_S3_3.bank",
 "battle_s2_11008_1_2-04": "Voice_Default_S3_3.bank",
 "battle_s2_11008_1_3-04": "Voice_Default_S3_3.bank",
 "battle_s2_11009_1_1": "Voice_Default_S4_3.bank",
 "battle_s2_11009_1_1-01": "Voice_Default_S4_3.bank",
 "battle_s2_11009_1_2": "Voice_Default_S4_3.bank",
 "battle_s2_11009_1_2-01": "Voice_Default_S4_3.bank",
 "battle_s2_11009_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s2_11010_1_1-01": "Voice_Default_S5_1.bank",
 "battle_s2_11010_1_1-02": "Voice_Default_S5_1.bank",
 "battle_s2_11010_1_1-03": "Voice_Default_S5_1.bank",
 "battle_s2_11010_1_2": "Voice_Default_S5_1.bank",
 "battle_s2_11010_1_2-01": "Voice_Default_S5_1.bank",
 "battle_s2_11010_1_2-03": "Voice_Default_S5_1.bank",
 "battle_s2_11011_1_1": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_1-02": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_1-03": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_2": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_2-02": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_2-03": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_3-02": "Voice_Default_S5_3.bank",
 "battle_s2_11011_1_3-03": "Voice_Default_S5_3.bank",
 "battle_s2_11012_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_1-04": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_11012_1_2-04": "Voice_Default_S5_4.bank",
 "battle_s2_11013_1_1": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_1-02": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_1-03": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_1-04": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_2": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s2_11013_1_2-03": "Voice_Default_S6_3.bank",
 "battle_s2_11014_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_2": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s2_11014_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_11015_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_1-03": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_2": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_3-03": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_4": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_5": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_6-01": "Voice_Default_S7_3.bank",
 "battle_s2_11015_1_7": "Voice_Default_S7_3.bank",
 "battle_s2_11016_1_1-05": "Voice_Default_S8_3.bank",
 "battle_s2_11016_1_1-06": "Voice_Default_S8_3.bank",
 "battle_s2_11016_1_3-04": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_2": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_3": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_3-01": "Voice_Default_S8_3.bank",
 "battle_s2_11017_1_4": "Voice_Default_S8_3.bank",
 "battle_s2_11101_1_1": "Voice_Default_0.bank",
 "battle_s2_11101_1_2": "Voice_Default_0.bank",
 "battle_s2_11102_1_1": "Voice_Default_0.bank",
 "battle_s2_11102_1_2": "Voice_Default_0.bank",
 "battle_s2_11103_1": "Voice_Default_0.bank",
 "battle_s2_11104_1_1": "Voice_Default_0.bank",
 "battle_s2_11104_1_1-01": "Voice_Default_0.bank",
 "battle_s2_11104_1_2": "Voice_Default_0.bank",
 "battle_s2_11104_1_3": "Voice_Default_0.bank",
 "battle_s2_11104_1_3-01": "Voice_Default_0.bank",
 "battle_s2_11105_1_1-02": "Voice_Default_S2_4.bank",
 "battle_s2_11105_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_11105_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s2_11105_1_2-02": "Voice_Default_S2_4.bank",
 "battle_s2_11107_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_11108_1_1_1": "Voice_Default_S4_1.bank",
 "battle_s2_11108_1_1_3": "Voice_Default_S4_1.bank",
 "battle_s2_11108_1_1_4-01": "Voice_Default_S4_1.bank",
 "battle_s2_11108_1_1_4-02": "Voice_Default_S4_1.bank",
 "battle_s2_11109_1": "Voice_Default_S4_3.bank",
 "battle_s2_11109_1-02": "Voice_Default_S4_3.bank",
 "battle_s2_11109_1-04": "Voice_Default_S4_3.bank",
 "battle_s2_11109_1-05": "Voice_Default_S4_3.bank",
 "battle_s2_11109_1-06": "Voice_Default_S4_3.bank",
 "battle_s2_11109_1-07": "Voice_Default_S4_3.bank",
 "battle_s2_11110_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s2_11110_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s2_11110_1_4": "Voice_Default_S4_4.bank",
 "battle_s2_11111_1_1": "Voice_Default_S5_2.bank",
 "battle_s2_11111_1_3": "Voice_Default_S5_2.bank",
 "battle_s2_11111_1_3-01": "Voice_Default_S5_2.bank",
 "battle_s2_11112_1_1": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_1-04": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s2_11112_1_2-04": "Voice_Default_S5_4.bank",
 "battle_s2_11113_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_11113_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s2_11113_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_11113_1_3": "Voice_Default_S6_4.bank",
 "battle_s2_11113_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s2_11114_1_1": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_1-03": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_2": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_2-01": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_2-03": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_3-01": "Voice_Default_S7_1.bank",
 "battle_s2_11114_1_3-02": "Voice_Default_S7_1.bank",
 "battle_s2_11115_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_1-03": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s2_11115_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s2_11116_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_11116_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s2_11116_1_2": "Voice_Default_S8_3.bank",
 "battle_s2_11116_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_11116_1_3": "Voice_Default_S8_3.bank",
 "battle_s2_11116_1_3-01": "Voice_Default_S8_3.bank",
 "battle_s2_11201_1": "Voice_Default_0.bank",
 "battle_s2_11202_1_1": "Voice_Default_0.bank",
 "battle_s2_11202_1_2": "Voice_Default_0.bank",
 "battle_s2_11202_1_3": "Voice_Default_0.bank",
 "battle_s2_11203_1": "Voice_Default_0.bank",
 "battle_s2_11204_1": "Voice_Default_0.bank",
 "battle_s2_11205_1": "Voice_Default_S2_2.bank",
 "battle_s2_11205_1-01": "Voice_Default_S2_2.bank",
 "battle_s2_11206_1_1": "Voice_Default_S2_4.bank",
 "battle_s2_11206_1_1_2": "Voice_Default_S2_4.bank",
 "battle_s2_11206_1_1_3": "Voice_Default_S2_4.bank",
 "battle_s2_11206_1_1_4": "Voice_Default_S2_4.bank",
 "battle_s2_11207_1_01": "Voice_Default_S3_1.bank",
 "battle_s2_11207_1_02": "Voice_Default_S3_1.bank",
 "battle_s2_11207_1_04": "Voice_Default_S3_1.bank",
 "battle_s2_11207_1_08": "Voice_Default_S3_1.bank",
 "battle_s2_11207_1_09": "Voice_Default_S3_1.bank",
 "battle_s2_11208_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s2_11208_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s2_11208_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s2_11208_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s2_11209_1_1_1-01": "Voice_Default_S4_2.bank",
 "battle_s2_11209_1_1_2": "Voice_Default_S4_2.bank",
 "battle_s2_11209_1_1_2-02": "Voice_Default_S4_2.bank",
 "battle_s2_11209_1_2_2-01": "Voice_Default_S4_2.bank",
 "battle_s2_11210_1-01": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-02": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-03": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-04": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-06": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-12": "Voice_Default_S5_3.bank",
 "battle_s2_11210_1-15": "Voice_Default_S5_3.bank",
 "battle_s2_11211_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s2_11211_1_2": "Voice_Default_S5_4.bank",
 "battle_s2_11211_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s2_11212_1_1-01": "Voice_Default_S6_1.bank",
 "battle_s2_11212_1_1-02": "Voice_Default_S6_1.bank",
 "battle_s2_11212_1_2": "Voice_Default_S6_1.bank",
 "battle_s2_11212_1_2-03": "Voice_Default_S6_1.bank",
 "battle_s2_11212_1_3": "Voice_Default_S6_1.bank",
 "battle_s2_11212_1_3-03": "Voice_Default_S6_1.bank",
 "battle_s2_11213_1_1": "Voice_Default_S6_4.bank",
 "battle_s2_11213_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s2_11213_1_1-04": "Voice_Default_S6_4.bank",
 "battle_s2_11213_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s2_11213_1_2-03": "Voice_Default_S6_4.bank",
 "battle_s2_11213_1_2-04": "Voice_Default_S6_4.bank",
 "battle_s2_11214_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_2": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_3": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_3-02": "Voice_Default_S7_3.bank",
 "battle_s2_11214_1_4-01": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_1": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_2-03": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_3": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_3-02": "Voice_Default_S7_3.bank",
 "battle_s2_11215_1_3-04": "Voice_Default_S7_3.bank",
 "battle_s2_11216_1_1": "Voice_Default_S7_4.bank",
 "battle_s2_11216_1_2": "Voice_Default_S7_4.bank",
 "battle_s2_11216_1_3": "Voice_Default_S7_4.bank",
 "battle_s2_11216_1_5": "Voice_Default_S7_4.bank",
 "battle_s2_11216_1_6": "Voice_Default_S7_4.bank",
 "battle_s2_11217_1_1": "Voice_Default_S8_3.bank",
 "battle_s2_11217_1_2-01": "Voice_Default_S8_3.bank",
 "battle_s2_11217_1_3": "Voice_Default_S8_3.bank",
 "battle_s2_11217_1_3-02": "Voice_Default_S8_3.bank",
 "battle_s2_hysteric_10312_1_1": "Voice_Default_S6_3.bank",
 "battle_s2_hysteric_10312_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s2_hysteric_10312_1_1-02": "Voice_Default_S6_3.bank",
 "battle_s2_hysteric_10312_1_1-04": "Voice_Default_S6_3.bank",
 "battle_s2_hysteric_10312_1_1-05": "Voice_Default_S6_3.bank",
 "battle_s3-1_10613_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10101_1_1": "Voice_Default_0.bank",
 "battle_s3_10101_1_2": "Voice_Default_0.bank",
 "battle_s3_10101_1_3": "Voice_Default_0.bank",
 "battle_s3_10101_1_4": "Voice_Default_0.bank",
 "battle_s3_10102_1_1": "Voice_Default_0.bank",
 "battle_s3_10102_1_2": "Voice_Default_0.bank",
 "battle_s3_10103_1_1": "Voice_Default_0.bank",
 "battle_s3_10103_1_2": "Voice_Default_0.bank",
 "battle_s3_10104_1_2": "Voice_Default_S2_3.bank",
 "battle_s3_10104_1_2_1": "Voice_Default_S2_3.bank",
 "battle_s3_10104_1_3": "Voice_Default_S2_3.bank",
 "battle_s3_10104_1_4": "Voice_Default_S2_3.bank",
 "battle_s3_10106_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10106_1_3": "Voice_Default_S2_4.bank",
 "battle_s3_10108_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s3_10108_1_1-04": "Voice_Default_S3_4.bank",
 "battle_s3_10108_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s3_10108_1_3-02": "Voice_Default_S3_4.bank",
 "battle_s3_10108_1_3-03": "Voice_Default_S3_4.bank",
 "battle_s3_10108_1_3-04": "Voice_Default_S3_4.bank",
 "battle_s3_10109_1_1-02": "Voice_Default_S4_3.bank",
 "battle_s3_10109_1_2-02": "Voice_Default_S4_3.bank",
 "battle_s3_10109_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s3_10109_1_3-02": "Voice_Default_S4_3.bank",
 "battle_s3_10109_1_3-03": "Voice_Default_S4_3.bank",
 "battle_s3_10109_1_4-7": "Voice_Default_S4_3.bank",
 "battle_s3_10110_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s3_10110_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_10110_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s3_10110_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10110_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s3_10110_1_txt": "Voice_Default_S4_4.bank",
 "battle_s3_10111_1_1-06": "Voice_Default_S5_4.bank",
 "battle_s3_10111_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s3_10111_1_3": "Voice_Default_S5_4.bank",
 "battle_s3_10112_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s3_10112_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_10112_1_3-02": "Voice_Default_S5_4.bank",
 "battle_s3_10113_1_2": "Voice_Default_S6_3.bank",
 "battle_s3_10113_1_2-01": "Voice_Default_S6_3.bank",
 "battle_s3_10113_1_3": "Voice_Default_S6_3.bank",
 "battle_s3_10114_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s3_10114_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10115_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s3_10115_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s3_10115_1_2": "Voice_Default_S7_3.bank",
 "battle_s3_10115_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s3_10115_1_6": "Voice_Default_S7_3.bank",
 "battle_s3_10116_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10116_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_10117_1_1": "Voice_Default_S8_3.bank",
 "battle_s3_10117_1_2": "Voice_Default_S8_3.bank",
 "battle_s3_10117_1_3": "Voice_Default_S8_3.bank",
 "battle_s3_10201_1": "Voice_Default_0.bank",
 "battle_s3_10202_1_1": "Voice_Default_0.bank",
 "battle_s3_10202_1_2": "Voice_Default_0.bank",
 "battle_s3_10202_1_3": "Voice_Default_0.bank",
 "battle_s3_10203_1_1": "Voice_Default_0.bank",
 "battle_s3_10203_1_2": "Voice_Default_0.bank",
 "battle_s3_10203_1_3": "Voice_Default_0.bank",
 "battle_s3_10204_1_1": "Voice_Default_0.bank",
 "battle_s3_10204_1_2": "Voice_Default_0.bank",
 "battle_s3_10205_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10205_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_10205_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s3_10205_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s3_10206_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10206_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_10207_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10207_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s3_10207_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s3_10207_1_4-01": "Voice_Default_S2_4.bank",
 "battle_s3_10208_1_1": "Voice_Default_S3_4.bank",
 "battle_s3_10208_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s3_10208_1_1-03": "Voice_Default_S3_4.bank",
 "battle_s3_10208_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s3_10208_1_3": "Voice_Default_S3_4.bank",
 "battle_s3_10209_1_1_1-01": "Voice_Default_S4_2.bank",
 "battle_s3_10209_1_1_3-02": "Voice_Default_S4_2.bank",
 "battle_s3_10209_1_3_1-02": "Voice_Default_S4_2.bank",
 "battle_s3_10209_1_3_2-01": "Voice_Default_S4_2.bank",
 "battle_s3_10210_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_4": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_6-01": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_6-02": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_6-03": "Voice_Default_S4_4.bank",
 "battle_s3_10210_1_txt": "Voice_Default_S4_4.bank",
 "battle_s3_10211_0": "Voice_Default_S5_4.bank",
 "battle_s3_10211_0-1": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1-00": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1_1": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_10211_1_3-02": "Voice_Default_S5_4.bank",
 "battle_s3_10212_1_2": "Voice_Default_S6_2.bank",
 "battle_s3_10212_1_2-01": "Voice_Default_S6_2.bank",
 "battle_s3_10213_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s3_10213_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10214_1_1-01": "Voice_Default_S7_1.bank",
 "battle_s3_10214_1_2-02": "Voice_Default_S7_1.bank",
 "battle_s3_10214_1_3": "Voice_Default_S7_1.bank",
 "battle_s3_10214_1_3-02": "Voice_Default_S7_1.bank",
 "battle_s3_10214_1_4-02": "Voice_Default_S7_1.bank",
 "battle_s3_10215_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s3_10215_1_3-03": "Voice_Default_S7_3.bank",
 "battle_s3_10216_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s3_10216_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s3_10216_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s3_10301_1_1": "Voice_Default_0.bank",
 "battle_s3_10301_1_3": "Voice_Default_0.bank",
 "battle_s3_10302_1_1": "Voice_Default_0.bank",
 "battle_s3_10302_1_2": "Voice_Default_0.bank",
 "battle_s3_10302_1_3": "Voice_Default_0.bank",
 "battle_s3_10302_1_4": "Voice_Default_0.bank",
 "battle_s3_10303_1": "Voice_Default_0.bank",
 "battle_s3_10304_1_1": "Voice_Default_0.bank",
 "battle_s3_10304_1_2": "Voice_Default_0.bank",
 "battle_s3_10305_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10305_1_1-03": "Voice_Default_S2_4.bank",
 "battle_s3_10305_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_10305_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s3_10305_1_2-02": "Voice_Default_S2_4.bank",
 "battle_s3_10305_1_3": "Voice_Default_S2_4.bank",
 "battle_s3_10306_1_1": "Voice_Default_S3_2.bank",
 "battle_s3_10308_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s3_10308_1_1-04": "Voice_Default_S3_4.bank",
 "battle_s3_10308_1_3-03": "Voice_Default_S3_4.bank",
 "battle_s3_10309_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_10309_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s3_10309_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10309_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s3_10309_1_3-02": "Voice_Default_S4_4.bank",
 "battle_s3_10309_1_3-03": "Voice_Default_S4_4.bank",
 "battle_s3_10310_1_1": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_1-01": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_2": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_2-01": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_3-01": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_4": "Voice_Default_S5_3.bank",
 "battle_s3_10310_1_4-01": "Voice_Default_S5_3.bank",
 "battle_s3_10311_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_1-04": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_2-04": "Voice_Default_S5_4.bank",
 "battle_s3_10311_1_3": "Voice_Default_S5_4.bank",
 "battle_s3_10312_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s3_10312_1_1-04": "Voice_Default_S6_3.bank",
 "battle_s3_10312_1_2-03": "Voice_Default_S6_3.bank",
 "battle_s3_10312_1_3": "Voice_Default_S6_3.bank",
 "battle_s3_10313_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_10313_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_10313_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10314_1_1": "Voice_Default_S7_2.bank",
 "battle_s3_10315_1_1": "Voice_Default_S8_3.bank",
 "battle_s3_10315_1_2": "Voice_Default_S8_3.bank",
 "battle_s3_10315_1_3": "Voice_Default_S8_3.bank",
 "battle_s3_10316_1": "Voice_Default_S8_3.bank",
 "battle_s3_10402_1": "Voice_Default_0.bank",
 "battle_s3_10403_1_1": "Voice_Default_0.bank",
 "battle_s3_10403_1_2": "Voice_Default_0.bank",
 "battle_s3_10404_1_1": "Voice_Default_0.bank",
 "battle_s3_10404_1_2": "Voice_Default_0.bank",
 "battle_s3_10404_1_3": "Voice_Default_0.bank",
 "battle_s3_10404_1_4": "Voice_Default_0.bank",
 "battle_s3_10407_1_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_1-02": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_2": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_3": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_3-01": "Voice_Default_S3_4.bank",
 "battle_s3_10407_1_1_3-02": "Voice_Default_S3_4.bank",
 "battle_s3_10408_1_1_2": "Voice_Default_S4_3.bank",
 "battle_s3_10408_1_1_3": "Voice_Default_S4_3.bank",
 "battle_s3_10408_1_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s3_10408_1_1_4": "Voice_Default_S4_3.bank",
 "battle_s3_10409_1_1_1": "Voice_Default_S4_4.bank",
 "battle_s3_10409_1_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s3_10409_1_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s3_10409_1_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10409_1_1_4-02": "Voice_Default_S4_4.bank",
 "battle_s3_10410_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s3_10410_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_10410_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s3_10410_1_txt": "Voice_Default_S4_4.bank",
 "battle_s3_10410_1_txt-01": "Voice_Default_S4_4.bank",
 "battle_s3_10411_1_1": "Voice_Default_S5_4.bank",
 "battle_s3_10411_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10411_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_10411_1_3-01": "Voice_Default_S5_4.bank",
 "battle_s3_10411_1_4-04": "Voice_Default_S5_4.bank",
 "battle_s3_10412_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10412_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s3_10412_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_2-01": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_4-01": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_4-02": "Voice_Default_S6_4.bank",
 "battle_s3_10413_1_4-03": "Voice_Default_S6_4.bank",
 "battle_s3_10414_1_2": "Voice_Default_S7_3.bank",
 "battle_s3_10415_1": "Voice_Default_S7_4.bank",
 "battle_s3_10415_2": "Voice_Default_S7_4.bank",
 "battle_s3_10415_5": "Voice_Default_S7_4.bank",
 "battle_s3_10415_6": "Voice_Default_S7_4.bank",
 "battle_s3_10415_7": "Voice_Default_S7_4.bank",
 "battle_s3_10415_8": "Voice_Default_S7_4.bank",
 "battle_s3_10416_1_1": "Voice_Default_S8_1.bank",
 "battle_s3_10416_1_2": "Voice_Default_S8_1.bank",
 "battle_s3_10416_1_3": "Voice_Default_S8_1.bank",
 "battle_s3_10416_1_4": "Voice_Default_S8_1.bank",
 "battle_s3_10501_1_1": "Voice_Default_0.bank",
 "battle_s3_10501_1_2": "Voice_Default_0.bank",
 "battle_s3_10501_1_3": "Voice_Default_0.bank",
 "battle_s3_10501_1_4": "Voice_Default_0.bank",
 "battle_s3_10502_1_1": "Voice_Default_0.bank",
 "battle_s3_10502_1_2": "Voice_Default_0.bank",
 "battle_s3_10502_1_3": "Voice_Default_0.bank",
 "battle_s3_10503_1_1": "Voice_Default_0.bank",
 "battle_s3_10503_1_2": "Voice_Default_0.bank",
 "battle_s3_10503_1_3": "Voice_Default_0.bank",
 "battle_s3_10503_1_4": "Voice_Default_0.bank",
 "battle_s3_10504_1_1": "Voice_Default_0.bank",
 "battle_s3_10504_1_2": "Voice_Default_0.bank",
 "battle_s3_10505_1_1": "Voice_Default_S2_1.bank",
 "battle_s3_10505_1_2": "Voice_Default_S2_1.bank",
 "battle_s3_10505_1_3": "Voice_Default_S2_1.bank",
 "battle_s3_10506_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10507_1": "Voice_Default_S3_2.bank",
 "battle_s3_10507_1-01": "Voice_Default_S3_2.bank",
 "battle_s3_10507_1-16": "Voice_Default_S3_2.bank",
 "battle_s3_10509_1_1_1-03": "Voice_Default_S4_1.bank",
 "battle_s3_10509_1_1_1-03-1": "Voice_Default_S4_1.bank",
 "battle_s3_10509_1_1_1-04-1": "Voice_Default_S4_1.bank",
 "battle_s3_10509_1_1_1-05": "Voice_Default_S4_1.bank",
 "battle_s3_10509_1_1_1-05-1": "Voice_Default_S4_1.bank",
 "battle_s3_10510_1": "Voice_Default_S4_4.bank",
 "battle_s3_10510_1-01": "Voice_Default_S4_4.bank",
 "battle_s3_10511_1_1": "Voice_Default_S5_1.bank",
 "battle_s3_10511_1_2": "Voice_Default_S5_1.bank",
 "battle_s3_10511_1_2-02": "Voice_Default_S5_1.bank",
 "battle_s3_10511_1_2-03": "Voice_Default_S5_1.bank",
 "battle_s3_10512_1_1-01": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_1-04": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_2-01": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_3": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_3-01": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_3-02": "Voice_Default_S6_3.bank",
 "battle_s3_10512_1_3-05": "Voice_Default_S6_3.bank",
 "battle_s3_10513_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10513_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_10513_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_10513_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10514_1_1": "Voice_Default_S7_3.bank",
 "battle_s3_10515_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_3-02": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_5": "Voice_Default_S7_4.bank",
 "battle_s3_10515_1_5-01": "Voice_Default_S7_4.bank",
 "battle_s3_10601_1_1": "Voice_Default_0.bank",
 "battle_s3_10601_1_2": "Voice_Default_0.bank",
 "battle_s3_10602_1_1": "Voice_Default_0.bank",
 "battle_s3_10602_1_2": "Voice_Default_0.bank",
 "battle_s3_10603_1": "Voice_Default_0.bank",
 "battle_s3_10604_1_1": "Voice_Default_0.bank",
 "battle_s3_10604_1_2": "Voice_Default_0.bank",
 "battle_s3_10604_1_3": "Voice_Default_0.bank",
 "battle_s3_10605_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10605_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_10606_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10606_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10606_1_2-02": "Voice_Default_S2_4.bank",
 "battle_s3_10606_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s3_10607_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10607_1_3": "Voice_Default_S2_4.bank",
 "battle_s3_10607_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s3_10608_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s3_10608_1_2": "Voice_Default_S3_4.bank",
 "battle_s3_10608_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s3_10608_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s3_10608_1_2-03": "Voice_Default_S3_4.bank",
 "battle_s3_10608_1_3": "Voice_Default_S3_4.bank",
 "battle_s3_10609_1_1_1": "Voice_Default_S4_4.bank",
 "battle_s3_10609_1_2_4": "Voice_Default_S4_4.bank",
 "battle_s3_10609_1_3_2": "Voice_Default_S4_4.bank",
 "battle_s3_10609_1_3_4": "Voice_Default_S4_4.bank",
 "battle_s3_10609_1_5_2": "Voice_Default_S4_4.bank",
 "battle_s3_10610_1_1": "Voice_Default_S5_2.bank",
 "battle_s3_10610_1_1-01": "Voice_Default_S5_2.bank",
 "battle_s3_10610_1_2": "Voice_Default_S5_2.bank",
 "battle_s3_10610_1_3-01": "Voice_Default_S5_2.bank",
 "battle_s3_10610_1_4": "Voice_Default_S5_2.bank",
 "battle_s3_10611_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_10611_1-01-1": "Voice_Default_S5_4.bank",
 "battle_s3_10611_1-02-1": "Voice_Default_S5_4.bank",
 "battle_s3_10611_1_3-02": "Voice_Default_S5_4.bank",
 "battle_s3_10611_1_4": "Voice_Default_S5_4.bank",
 "battle_s3_10611_1_4-01": "Voice_Default_S5_4.bank",
 "battle_s3_10612_1": "Voice_Default_S5_4.bank",
 "battle_s3_10612_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_10612_1-02": "Voice_Default_S5_4.bank",
 "battle_s3_10612_1-03": "Voice_Default_S5_4.bank",
 "battle_s3_10614_1_1": "Voice_Default_S7_3.bank",
 "battle_s3_10614_1_2": "Voice_Default_S7_3.bank",
 "battle_s3_10615_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10615_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_10615_1_3-03": "Voice_Default_S7_4.bank",
 "battle_s3_10616_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10617_1_1": "Voice_Default_S8_3.bank",
 "battle_s3_10617_1_2": "Voice_Default_S8_3.bank",
 "battle_s3_10617_2_1": "Voice_Default_S8_3.bank",
 "battle_s3_10702_1_1": "Voice_Default_0.bank",
 "battle_s3_10702_1_2": "Voice_Default_0.bank",
 "battle_s3_10703_1_1": "Voice_Default_0.bank",
 "battle_s3_10703_1_2": "Voice_Default_0.bank",
 "battle_s3_10703_1_3": "Voice_Default_0.bank",
 "battle_s3_10704_1_1": "Voice_Default_0.bank",
 "battle_s3_10704_1_2": "Voice_Default_0.bank",
 "battle_s3_10705_1_1": "Voice_Default_S2_2.bank",
 "battle_s3_10706_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10706_1_1-02": "Voice_Default_S2_4.bank",
 "battle_s3_10706_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s3_10706_1_4-02": "Voice_Default_S2_4.bank",
 "battle_s3_10707_1": "Voice_Default_S3_3.bank",
 "battle_s3_10708_1_1": "Voice_Default_S3_4.bank",
 "battle_s3_10709_1_1": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_1-04": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_2-04": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_4-03": "Voice_Default_S4_4.bank",
 "battle_s3_10709_1_4-04": "Voice_Default_S4_4.bank",
 "battle_s3_10711_1_1": "Voice_Default_S5_4.bank",
 "battle_s3_10711_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_1-03": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_3": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_3-01": "Voice_Default_S5_4.bank",
 "battle_s3_10712_1_4": "Voice_Default_S5_4.bank",
 "battle_s3_10713_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10713_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_10713_1_5": "Voice_Default_S6_4.bank",
 "battle_s3_10713_1_6": "Voice_Default_S6_4.bank",
 "battle_s3_10714_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10715_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10715_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_10715_1_3": "Voice_Default_S7_4.bank",
 "battle_s3_10715_1_5-02": "Voice_Default_S7_4.bank",
 "battle_s3_10716_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s3_10716_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s3_10716_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_10716_1_2-01": "Voice_Default_S7_4.bank",
 "battle_s3_10716_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s3_10717_1_1": "Voice_Default_S8_3.bank",
 "battle_s3_10717_1_2": "Voice_Default_S8_3.bank",
 "battle_s3_10717_1_3": "Voice_Default_S8_3.bank",
 "battle_s3_10801_1": "Voice_Default_0.bank",
 "battle_s3_10802_1_1": "Voice_Default_0.bank",
 "battle_s3_10802_1_2": "Voice_Default_0.bank",
 "battle_s3_10802_1_3": "Voice_Default_0.bank",
 "battle_s3_10803_1_1": "Voice_Default_0.bank",
 "battle_s3_10803_1_2": "Voice_Default_0.bank",
 "battle_s3_10804_1_1": "Voice_Default_0.bank",
 "battle_s3_10804_1_2": "Voice_Default_0.bank",
 "battle_s3_10805_1_1": "Voice_Default_S2_3.bank",
 "battle_s3_10805_1_2": "Voice_Default_S2_3.bank",
 "battle_s3_10806_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_3": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_3-02": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_4": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_4-01": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_4-02": "Voice_Default_S2_4.bank",
 "battle_s3_10806_1_5": "Voice_Default_S2_4.bank",
 "battle_s3_10807_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10807_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_10808_1_1-01": "Voice_Default_S3_4.bank",
 "battle_s3_10808_1_2": "Voice_Default_S3_4.bank",
 "battle_s3_10808_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s3_10808_1_2-03": "Voice_Default_S3_4.bank",
 "battle_s3_10808_1_3": "Voice_Default_S3_4.bank",
 "battle_s3_10808_1_3-01": "Voice_Default_S3_4.bank",
 "battle_s3_10809_1_1_1-01": "Voice_Default_S4_3.bank",
 "battle_s3_10809_1_1_2": "Voice_Default_S4_3.bank",
 "battle_s3_10809_1_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s3_10809_1_1_3-02": "Voice_Default_S4_3.bank",
 "battle_s3_10809_1_2_2": "Voice_Default_S4_3.bank",
 "battle_s3_10810_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_1-02": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_2-01": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_3-01": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_3-02": "Voice_Default_S4_4.bank",
 "battle_s3_10810_1_4-01": "Voice_Default_S4_4.bank",
 "battle_s3_10811_1_0-02": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_0-03": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s3_10811_1_3-02": "Voice_Default_S5_4.bank",
 "battle_s3_10812_1_001": "Voice_Default_S6_3.bank",
 "battle_s3_10812_1_003": "Voice_Default_S6_3.bank",
 "battle_s3_10813_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10813_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10814_1_1": "Voice_Default_S7_3.bank",
 "battle_s3_10814_1_2": "Voice_Default_S7_3.bank",
 "battle_s3_10815_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_2-03": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_3-01": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_4-01": "Voice_Default_S7_4.bank",
 "battle_s3_10815_1_4-03": "Voice_Default_S7_4.bank",
 "battle_s3_10816_1_1": "Voice_Default_S8_1.bank",
 "battle_s3_10816_1_1-02": "Voice_Default_S8_1.bank",
 "battle_s3_10816_1_2-02": "Voice_Default_S8_1.bank",
 "battle_s3_10816_1_3-01": "Voice_Default_S8_1.bank",
 "battle_s3_10816_1_3-02": "Voice_Default_S8_1.bank",
 "battle_s3_10816_1_4-01": "Voice_Default_S8_1.bank",
 "battle_s3_10901_1_1": "Voice_Default_0.bank",
 "battle_s3_10901_1_3": "Voice_Default_0.bank",
 "battle_s3_10901_1_4": "Voice_Default_0.bank",
 "battle_s3_10902_1_1": "Voice_Default_0.bank",
 "battle_s3_10902_1_2": "Voice_Default_0.bank",
 "battle_s3_10903_1_1": "Voice_Default_0.bank",
 "battle_s3_10903_1_2": "Voice_Default_0.bank",
 "battle_s3_10904_1_1": "Voice_Default_0.bank",
 "battle_s3_10904_1_2": "Voice_Default_0.bank",
 "battle_s3_10904_1_3": "Voice_Default_0.bank",
 "battle_s3_10905_1_1": "Voice_Default_S2_1.bank",
 "battle_s3_10905_1_2": "Voice_Default_S2_1.bank",
 "battle_s3_10905_1_3": "Voice_Default_S2_1.bank",
 "battle_s3_10906_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_10906_1_2-01": "Voice_Default_S2_4.bank",
 "battle_s3_10906_1_3": "Voice_Default_S2_4.bank",
 "battle_s3_10907_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_10908_1_1": "Voice_Default_S3_4.bank",
 "battle_s3_10908_1_2": "Voice_Default_S3_4.bank",
 "battle_s3_10909_1_1": "Voice_Default_S4_4.bank",
 "battle_s3_10909_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_10909_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s3_10909_1_3-02": "Voice_Default_S4_4.bank",
 "battle_s3_10910_1_1-01": "Voice_Default_S4_4.bank",
 "battle_s3_10910_1_1-02": "Voice_Default_S4_4.bank",
 "battle_s3_10911_1_1": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_1-02": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_2": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_2-03": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_3": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_4": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_4-03": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_5": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_5-02": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_5-03": "Voice_Default_S5_3.bank",
 "battle_s3_10911_1_6": "Voice_Default_S5_3.bank",
 "battle_s3_10912_1_1": "Voice_Default_S6_1.bank",
 "battle_s3_10912_1_1-01": "Voice_Default_S6_1.bank",
 "battle_s3_10912_1_2": "Voice_Default_S6_1.bank",
 "battle_s3_10912_1_2-02": "Voice_Default_S6_1.bank",
 "battle_s3_10912_1_2-03": "Voice_Default_S6_1.bank",
 "battle_s3_10912_1_3": "Voice_Default_S6_1.bank",
 "battle_s3_10913_1_1": "Voice_Default_S6_3.bank",
 "battle_s3_10913_1_2": "Voice_Default_S6_3.bank",
 "battle_s3_10913_1_3": "Voice_Default_S6_3.bank",
 "battle_s3_10914_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_3-01": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s3_10914_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_10915_1_2-02": "Voice_Default_S7_4.bank",
 "battle_s3_10915_1_4": "Voice_Default_S7_4.bank",
 "battle_s3_10915_1_4-01": "Voice_Default_S7_4.bank",
 "battle_s3_10916_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_10916_1_1-01": "Voice_Default_S7_4.bank",
 "battle_s3_10916_1_1-02": "Voice_Default_S7_4.bank",
 "battle_s3_10917_1_a_2": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-01": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-02": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-05": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-06": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-07": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_a_2-08": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_b_1": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_b_2": "Voice_Default_S8_2.bank",
 "battle_s3_10917_1_b_3": "Voice_Default_S8_2.bank",
 "battle_s3_11001_1_3": "Voice_Default_0.bank",
 "battle_s3_11002_1_1": "Voice_Default_0.bank",
 "battle_s3_11002_1_2": "Voice_Default_0.bank",
 "battle_s3_11003_1_1": "Voice_Default_0.bank",
 "battle_s3_11003_1_2": "Voice_Default_0.bank",
 "battle_s3_11004_1": "Voice_Default_0.bank",
 "battle_s3_11005_1_1": "Voice_Default_0.bank",
 "battle_s3_11005_1_2": "Voice_Default_0.bank",
 "battle_s3_11006_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_11006_1_2-03": "Voice_Default_S2_4.bank",
 "battle_s3_11007_1_1": "Voice_Default_S2_4.bank",
 "battle_s3_11007_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_11007_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_11008_1-02": "Voice_Default_S3_3.bank",
 "battle_s3_11010_1_2-02": "Voice_Default_S5_1.bank",
 "battle_s3_11010_1_2-04": "Voice_Default_S5_1.bank",
 "battle_s3_11010_1_3-01": "Voice_Default_S5_1.bank",
 "battle_s3_11010_1_3-02": "Voice_Default_S5_1.bank",
 "battle_s3_11010_1_3-03": "Voice_Default_S5_1.bank",
 "battle_s3_11011_1_1-01": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_1-02": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_2-03": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_3": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_3-02": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_4-01": "Voice_Default_S5_3.bank",
 "battle_s3_11011_1_4-02": "Voice_Default_S5_3.bank",
 "battle_s3_11012_1_1": "Voice_Default_S5_4.bank",
 "battle_s3_11012_1_1-01": "Voice_Default_S5_4.bank",
 "battle_s3_11012_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s3_11012_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_11012_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_11012_1_3-02": "Voice_Default_S5_4.bank",
 "battle_s3_11013_1_2-01": "Voice_Default_S6_3.bank",
 "battle_s3_11013_1_3": "Voice_Default_S6_3.bank",
 "battle_s3_11013_1_4-01": "Voice_Default_S6_3.bank",
 "battle_s3_11014_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_11014_1_4-01": "Voice_Default_S6_4.bank",
 "battle_s3_11014_1_5": "Voice_Default_S6_4.bank",
 "battle_s3_11014_1_6-02": "Voice_Default_S6_4.bank",
 "battle_s3_11014_1_7-01": "Voice_Default_S6_4.bank",
 "battle_s3_11015_1_2-02": "Voice_Default_S7_3.bank",
 "battle_s3_11015_1_5": "Voice_Default_S7_3.bank",
 "battle_s3_11015_1_6": "Voice_Default_S7_3.bank",
 "battle_s3_11015_1_7": "Voice_Default_S7_3.bank",
 "battle_s3_11017_1": "Voice_Default_S8_3.bank",
 "battle_s3_11101_1": "Voice_Default_0.bank",
 "battle_s3_11102_1_1": "Voice_Default_0.bank",
 "battle_s3_11102_1_2": "Voice_Default_0.bank",
 "battle_s3_11103_1": "Voice_Default_0.bank",
 "battle_s3_11104_1": "Voice_Default_0.bank",
 "battle_s3_11105_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_11105_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_11105_1_3-01": "Voice_Default_S2_4.bank",
 "battle_s3_11105_1_4": "Voice_Default_S2_4.bank",
 "battle_s3_11107_1_1": "Voice_Default_S3_4.bank",
 "battle_s3_11107_1_2": "Voice_Default_S3_4.bank",
 "battle_s3_11107_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s3_11107_1_2-02": "Voice_Default_S3_4.bank",
 "battle_s3_11108_1_1_3": "Voice_Default_S4_1.bank",
 "battle_s3_11108_1_1_4-02": "Voice_Default_S4_1.bank",
 "battle_s3_11108_1_1_4-03": "Voice_Default_S4_1.bank",
 "battle_s3_11108_1_2-01": "Voice_Default_S4_1.bank",
 "battle_s3_11108_1_2-1": "Voice_Default_S4_1.bank",
 "battle_s3_11109_1_2-01": "Voice_Default_S4_3.bank",
 "battle_s3_11109_1_2-02": "Voice_Default_S4_3.bank",
 "battle_s3_11109_1_3-01": "Voice_Default_S4_3.bank",
 "battle_s3_11110_1_1": "Voice_Default_S4_4.bank",
 "battle_s3_11110_1_1-02": "Voice_Default_S4_4.bank",
 "battle_s3_11110_1_2": "Voice_Default_S4_4.bank",
 "battle_s3_11110_1_2-02": "Voice_Default_S4_4.bank",
 "battle_s3_11110_1_3": "Voice_Default_S4_4.bank",
 "battle_s3_11110_1_4": "Voice_Default_S4_4.bank",
 "battle_s3_11111_1_1-01": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_2-02": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_3-02": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_4-01": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_5": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_5-01": "Voice_Default_S5_2.bank",
 "battle_s3_11111_1_5-02": "Voice_Default_S5_2.bank",
 "battle_s3_11112_1_1": "Voice_Default_S5_4.bank",
 "battle_s3_11112_1_1-02": "Voice_Default_S5_4.bank",
 "battle_s3_11112_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_11112_1_3-01": "Voice_Default_S5_4.bank",
 "battle_s3_11113_1_1": "Voice_Default_S6_4.bank",
 "battle_s3_11113_1_2": "Voice_Default_S6_4.bank",
 "battle_s3_11113_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s3_11114_1_1-01-1": "Voice_Default_S7_1.bank",
 "battle_s3_11114_1_3": "Voice_Default_S7_1.bank",
 "battle_s3_11114_1_4-01": "Voice_Default_S7_1.bank",
 "battle_s3_11115_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_11115_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_11116_1_1": "Voice_Default_S8_3.bank",
 "battle_s3_11116_1_1-01": "Voice_Default_S8_3.bank",
 "battle_s3_11116_1_1-02": "Voice_Default_S8_3.bank",
 "battle_s3_11116_1_2": "Voice_Default_S8_3.bank",
 "battle_s3_11201_1_1": "Voice_Default_0.bank",
 "battle_s3_11201_1_2": "Voice_Default_0.bank",
 "battle_s3_11202_1_1": "Voice_Default_0.bank",
 "battle_s3_11202_1_2": "Voice_Default_0.bank",
 "battle_s3_11202_1_3": "Voice_Default_0.bank",
 "battle_s3_11202_1_4": "Voice_Default_0.bank",
 "battle_s3_11203_1_1": "Voice_Default_0.bank",
 "battle_s3_11203_1_2": "Voice_Default_0.bank",
 "battle_s3_11203_1_4": "Voice_Default_0.bank",
 "battle_s3_11204_1_1": "Voice_Default_0.bank",
 "battle_s3_11204_1_2": "Voice_Default_0.bank",
 "battle_s3_11204_1_3": "Voice_Default_0.bank",
 "battle_s3_11204_1_4": "Voice_Default_0.bank",
 "battle_s3_11205_1_1-01": "Voice_Default_S2_2.bank",
 "battle_s3_11205_1_2-01": "Voice_Default_S2_2.bank",
 "battle_s3_11205_1_4-01": "Voice_Default_S2_2.bank",
 "battle_s3_11206_1_1-01": "Voice_Default_S2_4.bank",
 "battle_s3_11206_1_1-02": "Voice_Default_S2_4.bank",
 "battle_s3_11206_1_1_03_1": "Voice_Default_S2_4.bank",
 "battle_s3_11206_1_2": "Voice_Default_S2_4.bank",
 "battle_s3_11207_1_01": "Voice_Default_S3_1.bank",
 "battle_s3_11208_1_1": "Voice_Default_S3_4.bank",
 "battle_s3_11208_1_2-01": "Voice_Default_S3_4.bank",
 "battle_s3_11208_1_3": "Voice_Default_S3_4.bank",
 "battle_s3_11209_1": "Voice_Default_S4_2.bank",
 "battle_s3_11209_2": "Voice_Default_S4_2.bank",
 "battle_s3_11210_1-02": "Voice_Default_S5_3.bank",
 "battle_s3_11211_1_2": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_2-01": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_2-02": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_2-03": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_2-04": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_2-05": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_3": "Voice_Default_S5_4.bank",
 "battle_s3_11211_1_3-03": "Voice_Default_S5_4.bank",
 "battle_s3_11212_1_1": "Voice_Default_S6_1.bank",
 "battle_s3_11212_1_3": "Voice_Default_S6_1.bank",
 "battle_s3_11213_1_1-02": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_1-03": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_2-02": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_3": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_3-02": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_3-03": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_4": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_5": "Voice_Default_S6_4.bank",
 "battle_s3_11213_1_5-01": "Voice_Default_S6_4.bank",
 "battle_s3_11214_1_1-01": "Voice_Default_S7_3.bank",
 "battle_s3_11214_1_2-03": "Voice_Default_S7_3.bank",
 "battle_s3_11214_1_3": "Voice_Default_S7_3.bank",
 "battle_s3_11214_1_3-01": "Voice_Default_S7_3.bank",
 "battle_s3_11214_1_5": "Voice_Default_S7_3.bank",
 "battle_s3_11214_1_6": "Voice_Default_S7_3.bank",
 "battle_s3_11215_1_1-02": "Voice_Default_S7_3.bank",
 "battle_s3_11215_1_2-01": "Voice_Default_S7_3.bank",
 "battle_s3_11215_1_3": "Voice_Default_S7_3.bank",
 "battle_s3_11216_1_1": "Voice_Default_S7_4.bank",
 "battle_s3_11216_1_2": "Voice_Default_S7_4.bank",
 "battle_s3_11216_1_3": "Voice_Default_S7_4.bank",
 "battle_s3_11216_1_4": "Voice_Default_S7_4.bank",
 "battle_s3_11216_1_5": "Voice_Default_S7_4.bank",
 "battle_s3_11217_1": "Voice_Default_S8_3.bank",
 "battle_s3_hysteric_10312_1_1": "Voice_Default_S6_3.bank",
 "battle_s3_hysteric_10312_1_2-02": "Voice_Default_S6_3.bank",
 "battle_s3_hysteric_10312_1_4": "Voice_Default_S6_3.bank",
 "battle_s4_10113_1_0-04": "Voice_Default_S6_3.bank",
 "battle_s4_10113_1_0-05": "Voice_Default_S6_3.bank",
 "battle_s4_10213_1_1-01": "Voice_Default_S6_4.bank",
 "battle_s4_10213_1_2": "Voice_Default_S6_4.bank",
 "battle_s4_10512_1": "Voice_Default_S6_3.bank",
 "battle_s4_10512_2": "Voice_Default_S6_3.bank",
 "battle_s4_11010_3-02": "Voice_Default_S5_1.bank",
 "battle_s4_8173_1-02": "Voice_Default_S4_3.bank",
 "battle_s_1_10405": "Voice_Default_S2_4.bank",
 "battle_s_1_10405-02": "Voice_Default_S2_4.bank",
 "battle_s_1_10405-08": "Voice_Default_S2_4.bank",
 "battle_s_1_10405-15": "Voice_Default_S2_4.bank",
 "battle_s_1_10405-16": "Voice_Default_S2_4.bank",
 "battle_s_1_10405-18": "Voice_Default_S2_4.bank",
 "battle_special_10115_16-2": "Voice_Default_S7_3.bank",
 "battle_special_10116_2": "Voice_Default_S7_4.bank",
 "battle_special_10117_1_1": "Voice_Default_S8_3.bank",
 "battle_special_10117_1_2": "Voice_Default_S8_3.bank",
 "battle_special_10117_1_4": "Voice_Default_S8_3.bank",
 "battle_special_10213_1": "Voice_Default_S6_4.bank",
 "battle_special_10214_4": "Voice_Default_S7_1.bank",
 "battle_special_10216_5": "Voice_Default_S7_4.bank",
 "battle_special_10216_6": "Voice_Default_S7_4.bank",
 "battle_special_10315_2_1": "Voice_Default_S8_3.bank",
 "battle_special_10315_2_2-01": "Voice_Default_S8_3.bank",
 "battle_special_10315_2_2-02": "Voice_Default_S8_3.bank",
 "battle_special_10315_4": "Voice_Default_S8_3.bank",
 "battle_special_10316_1": "Voice_Default_S8_3.bank",
 "battle_special_10316_10": "Voice_Default_S8_3.bank",
 "battle_special_10316_2_3": "Voice_Default_S8_3.bank",
 "battle_special_10316_3": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_1": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_1-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_2-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_4-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_5": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_5-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_4_6": "Voice_Default_S8_3.bank",
 "battle_special_10316_5": "Voice_Default_S8_3.bank",
 "battle_special_10316_6_1-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_6_2": "Voice_Default_S8_3.bank",
 "battle_special_10316_6_2-01": "Voice_Default_S8_3.bank",
 "battle_special_10316_6_3": "Voice_Default_S8_3.bank",
 "battle_special_10316_6_4": "Voice_Default_S8_3.bank",
 "battle_special_10316_9": "Voice_Default_S8_3.bank",
 "battle_special_10412_2": "Voice_Default_S6_4.bank",
 "battle_special_10412_2-01": "Voice_Default_S6_4.bank",
 "battle_special_10412_4_A": "Voice_Default_S6_4.bank",
 "battle_special_10414_1-3": "Voice_Default_S7_3.bank",
 "battle_special_10414_3": "Voice_Default_S7_3.bank",
 "battle_special_10414_4": "Voice_Default_S7_3.bank",
 "battle_special_10415_1": "Voice_Default_S7_4.bank",
 "battle_special_10415_10": "Voice_Default_S7_4.bank",
 "battle_special_10415_11": "Voice_Default_S7_4.bank",
 "battle_special_10415_1_2": "Voice_Default_S7_4.bank",
 "battle_special_10415_4": "Voice_Default_S7_4.bank",
 "battle_special_10415_5": "Voice_Default_S7_4.bank",
 "battle_special_10415_6": "Voice_Default_S7_4.bank",
 "battle_special_10415_7": "Voice_Default_S7_4.bank",
 "battle_special_10415_8": "Voice_Default_S7_4.bank",
 "battle_special_10415_9": "Voice_Default_S7_4.bank",
 "battle_special_10415_9_1": "Voice_Default_S7_4.bank",
 "battle_special_10415_9_2": "Voice_Default_S7_4.bank",
 "battle_special_10415_9_3": "Voice_Default_S7_4.bank",
 "battle_special_10416_1_1": "Voice_Default_S8_1.bank",
 "battle_special_10416_1_2": "Voice_Default_S8_1.bank",
 "battle_special_10416_1_3": "Voice_Default_S8_1.bank",
 "battle_special_10416_1_4": "Voice_Default_S8_1.bank",
 "battle_special_10514_4": "Voice_Default_S7_3.bank",
 "battle_special_10514_5": "Voice_Default_S7_3.bank",
 "battle_special_10514_6-1": "Voice_Default_S7_3.bank",
 "battle_special_10514_6-2": "Voice_Default_S7_3.bank",
 "battle_special_10514_6-3": "Voice_Default_S7_3.bank",
 "battle_special_10514_6-4": "Voice_Default_S7_3.bank",
 "battle_special_10515_1": "Voice_Default_S7_4.bank",
 "battle_special_10611_2_1-01": "Voice_Default_S5_4.bank",
 "battle_special_10611_2_2": "Voice_Default_S5_4.bank",
 "battle_special_10611_4-01": "Voice_Default_S5_4.bank",
 "battle_special_10614_2": "Voice_Default_S7_3.bank",
 "battle_special_10614_3": "Voice_Default_S7_3.bank",
 "battle_special_10614_4": "Voice_Default_S7_3.bank",
 "battle_special_10614_4-1": "Voice_Default_S7_3.bank",
 "battle_special_10614_7": "Voice_Default_S7_3.bank",
 "battle_special_10714_2-01": "Voice_Default_S6_4.bank",
 "battle_special_10714_2-02": "Voice_Default_S6_4.bank",
 "battle_special_10715_1_1": "Voice_Default_S7_4.bank",
 "battle_special_10715_2": "Voice_Default_S7_4.bank",
 "battle_special_10715_2_1": "Voice_Default_S7_4.bank",
 "battle_special_10715_2_2": "Voice_Default_S7_4.bank",
 "battle_special_10717_3": "Voice_Default_S8_3.bank",
 "battle_special_10813_1": "Voice_Default_S6_4.bank",
 "battle_special_10813_2": "Voice_Default_S6_4.bank",
 "battle_special_10813_3": "Voice_Default_S6_4.bank",
 "battle_special_10813_3-01": "Voice_Default_S6_4.bank",
 "battle_special_10813_4": "Voice_Default_S6_4.bank",
 "battle_special_10813_5": "Voice_Default_S6_4.bank",
 "battle_special_10813_6": "Voice_Default_S6_4.bank",
 "battle_special_10813_7": "Voice_Default_S6_4.bank",
 "battle_special_10815_3_1": "Voice_Default_S7_4.bank",
 "battle_special_10815_3_2": "Voice_Default_S7_4.bank",
 "battle_special_10816_3_1-01": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_1-02": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_1-03": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_1-04": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_2": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_2-01": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_2-03": "Voice_Default_S8_1.bank",
 "battle_special_10816_3_2-04": "Voice_Default_S8_1.bank",
 "battle_special_10916_3": "Voice_Default_S7_4.bank",
 "battle_special_10916_4": "Voice_Default_S7_4.bank",
 "battle_special_10916_5_2": "Voice_Default_S7_4.bank",
 "battle_special_10916_7": "Voice_Default_S7_4.bank",
 "battle_special_10917_1": "Voice_Default_S8_2.bank",
 "battle_special_10917_2": "Voice_Default_S8_2.bank",
 "battle_special_10917_4_a": "Voice_Default_S8_2.bank",
 "battle_special_10917_4_c": "Voice_Default_S8_2.bank",
 "battle_special_11017_10": "Voice_Default_S8_3.bank",
 "battle_special_11017_1_1": "Voice_Default_S8_3.bank",
 "battle_special_11017_1_3": "Voice_Default_S8_3.bank",
 "battle_special_11017_2": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_1": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_1-01": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_2-01": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_4": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_5": "Voice_Default_S8_3.bank",
 "battle_special_11017_3_9": "Voice_Default_S8_3.bank",
 "battle_special_11017_4": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_1-01": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_2-01": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_3": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_4": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_6": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_8": "Voice_Default_S8_3.bank",
 "battle_special_11017_5_9": "Voice_Default_S8_3.bank",
 "battle_special_11017_6": "Voice_Default_S8_3.bank",
 "battle_special_11017_9": "Voice_Default_S8_3.bank",
 "battle_special_11114_3": "Voice_Default_S7_1.bank",
 "battle_special_11114_4": "Voice_Default_S7_1.bank",
 "battle_special_11115_1": "Voice_Default_S7_4.bank",
 "battle_special_11115_10_1-01": "Voice_Default_S7_4.bank",
 "battle_special_11115_10_1-02": "Voice_Default_S7_4.bank",
 "battle_special_11115_10_2-03": "Voice_Default_S7_4.bank",
 "battle_special_11115_2_1": "Voice_Default_S7_4.bank",
 "battle_special_11115_2_2": "Voice_Default_S7_4.bank",
 "battle_special_11115_2_3": "Voice_Default_S7_4.bank",
 "battle_special_11115_3": "Voice_Default_S7_4.bank",
 "battle_special_11115_6": "Voice_Default_S7_4.bank",
 "battle_special_11115_9": "Voice_Default_S7_4.bank",
 "battle_special_11115_9-01": "Voice_Default_S7_4.bank",
 "battle_special_11116_3_2": "Voice_Default_S8_3.bank",
 "battle_special_11213_3": "Voice_Default_S6_4.bank",
 "battle_special_11213_4": "Voice_Default_S6_4.bank",
 "battle_special_11213_5": "Voice_Default_S6_4.bank",
 "battle_special_11213_6": "Voice_Default_S6_4.bank",
 "battle_special_11213_7": "Voice_Default_S6_4.bank",
 "battle_special_11213_8": "Voice_Default_S6_4.bank",
 "battle_special_11215_1": "Voice_Default_S7_3.bank",
 "battle_special_11215_1-01": "Voice_Default_S7_3.bank",
 "battle_special_11216_4_2": "Voice_Default_S7_4.bank",
 "battle_special_11216_4_3": "Voice_Default_S7_4.bank",
 "battle_special_11216_4_4": "Voice_Default_S7_4.bank",
 "battle_special_11216_4_5": "Voice_Default_S7_4.bank",
 "battle_special_11217_1_1": "Voice_Default_S8_3.bank",
 "battle_special_11217_1_2": "Voice_Default_S8_3.bank",
 "battle_special_11217_3": "Voice_Default_S8_3.bank",
 "formation_11216_1": "Voice_Default_S7_4.bank"
})
INDEX['pins'].update({
 "Voice_Default_S2_1.assets.bank": "d698741f02df7fdb4f0a454bbff61afc60f2ee1f6d6629925a630eedccc09e50",
 "Voice_Default_S2_1.bank": "1ffad6417297204370decd8c21b85364771aa41678f37af64723912ceb1086f2",
 "Voice_Default_S2_2.assets.bank": "868353b0bcd051cc7a907dd26e237f860f740730fb9b79bdd3b481f65c0b5fea",
 "Voice_Default_S2_2.bank": "aafbb0f35d0021e94898570d7720b3e9742c718673e82a3786b861ec5ee31e4c",
 "Voice_Default_S2_3.assets.bank": "b3aead527da28259bcce783cbb3b81fd753476427fe95c3eb331b13b8abbebd5",
 "Voice_Default_S2_3.bank": "68d0bc2f85b71e10738357ff6c675c58ce6243df2c83f25c0b6404767946f7c5",
 "Voice_Default_S2_4.assets.bank": "02a7b507905795fa164af15a20635cc0469eb4f3df7e4cbaa8d0e32350114d3e",
 "Voice_Default_S2_4.bank": "82225ec5c6d28d37ae5d0a1b3957d50db622c72265e508164bb49fc1f2f0027b",
 "Voice_Default_S3_1.assets.bank": "efe777a749600f97ed9c904704f81ec791afad00617cf1d5e4d494f772bcebfe",
 "Voice_Default_S3_1.bank": "41a3895b7f1f55017cc657cd42a2d55d2f8d05aa453822b260a4cd9dddb18eda",
 "Voice_Default_S4_1.assets.bank": "c9323559223f4f62ff9fa81ef67f4c8c66445d454ca42da9036929e9b64ed9b2",
 "Voice_Default_S4_1.bank": "91b286fa74273edfe4b34966e8e562b5318d65ce7b050829b14320fa93522bf9",
 "Voice_Default_S6_1.assets.bank": "cc1d31d640c61ce3c42161d3fd8587002969089f36b54bdbdff746a2e16e0160",
 "Voice_Default_S6_1.bank": "9b5be4577b26920fff287ee819ee930ea8f052a425aebf50e9ebf3e7d5601558"
})
_CATALOG=[
 "9ef9b9141898f7cf22053c86221219b09532149d1bf6b590f61a558a9cf26020",
 "4925d81357c94464bc0989af943459c0a0075bba28312ac1ef05d56ecdcca461"
]
_SHARED_VOICE=frozenset([
 "10SV-038_a_1",
 "10SV-038_a_2",
 "10SV-038_b",
 "10SV-038_b-01",
 "10SV-039_1",
 "10SV-039_2",
 "10SV-040",
 "10SV-044_a_1",
 "10SV-044_a_2",
 "10SV-044_a_3",
 "10SV-044_b_1",
 "10SV-044_b_2",
 "10SV-044_b_3",
 "10SV-088_c-01",
 "10SV-100",
 "10SV-100-01",
 "6SV-001_3-01",
 "6SV-001_3-02",
 "6SV-002_1-01",
 "6SV-002_2",
 "6SV-002_3",
 "6SV-002_4-01",
 "6SV-002_4-02",
 "85SV-030_1_1",
 "85SV-030_1_2",
 "85SV-030_2_1",
 "85SV-030_2_1-01",
 "85SV-054_1_1-01",
 "85SV-054_1_2",
 "85SV-054_1_2-01",
 "85SV-054_2_1",
 "85SV-054_2_1-01",
 "85SV-054_2_2",
 "85SV-054_2_2-02",
 "85SV-054_2_3-02",
 "85SV-054_2_4",
 "85SV-054_2_4-01",
 "85SV-054_2_4-02",
 "85SV-056",
 "85SV-063_1_1-01",
 "85SV-063_1_1-02",
 "85SV-063_1_2",
 "85SV-063_1_2-01",
 "85SV-063_1_2-02",
 "85SV-063_2_2-01",
 "85SV-063_2_2-02",
 "85SV-063_2_3-02",
 "85SV-065_2",
 "8SV-BR-B-001-01",
 "8SV-BR-B-002",
 "8SV-BR-B-002-01",
 "8SV-BR-B-002-03",
 "8SV-BR-B-003",
 "8SV-BR-B-003-01",
 "8SV-BR-G-008",
 "952SV-007",
 "9SV-BAT10-BR1-1",
 "9SV-BAT10-BR11-1",
 "9SV-BAT10-BR11-1-01",
 "9SV-BAT10-BR11-1-02",
 "9SV-BAT10-BR11-1-03",
 "9SV-BAT10-BR2-2-01",
 "9SV-BAT10-BR2-2-02",
 "9SV-BAT10-BR2-2-03",
 "9SV-BAT10-BR4-2-02",
 "9SV-BAT10-BR4-2-04",
 "9SV-BAT10-BR4-3-04",
 "9SV-BAT10-BR5-1",
 "9SV-BAT10-BR9-2",
 "9SV-BAT14-BR1-1",
 "9SV-BAT14-BR1-1-02",
 "9SV-BAT14-BR2-1",
 "9SV-BAT14-BR2-1-01",
 "9SV-BAT14-BR2-1-03",
 "9SV-BAT14-BR2-2-01",
 "9SV-BAT14-BR3-2",
 "9SV-BAT16-05-1",
 "9SV-BAT16-05-2",
 "9SV-BAT16-05-3-01",
 "9SV-BAT16-05-4-01",
 "9SV-BAT16-05-5-01",
 "9SV-BAT16-06-1",
 "9SV-BAT16-06-2",
 "9SV-BAT16-06-6-01",
 "9SV-BAT16-BR1-01",
 "9SV-BAT16-BR1-04",
 "9SV-BAT16-BR1-05",
 "9SV-BAT16-BR2-1-01",
 "9SV-BAT16-BR2-2-02",
 "9SV-BAT16-BR2-2-03",
 "9SV-BAT16-BR3-1-04",
 "9SV-BAT16-BR3-3-02",
 "9SV-BAT17-BR1-1",
 "9SV-BAT17-BR1-1-01",
 "9SV-BAT17-BR1-1-03",
 "9SV-BAT17-BR1-1-04",
 "9SV-BAT17-BR1-2-01",
 "9SV-BAT17-BR1-2-02",
 "9SV-BAT17-BR1-2-03",
 "9SV-BAT17-BR1-2-04",
 "9SV-BAT17-BR1-3-01",
 "9SV-BAT17-BR1-3-02",
 "9SV-BAT17-BR1-3-03",
 "9SV-BAT17-BR2-1",
 "9SV-BAT17-BR2-1-01",
 "9SV-BAT17-BR2-1-02",
 "9SV-BAT17-BR2-2-01",
 "9SV-BAT17-BR2-4-01",
 "9SV-BAT17-BR3-1-06",
 "9SV-BAT17-BR3-2-08",
 "9SV-BAT17-BR4-2",
 "9SV-BAT17-BR4-2-03",
 "9SV-BAT17-BR5-2-01",
 "9SV-BAT18-BR1-1",
 "9SV-BAT18-BR1-1-02",
 "9SV-BAT18-BR1-1-03",
 "9SV-BAT18-BR1-1-04",
 "9SV-BAT18-BR2-1",
 "9SV-BAT18-BR2-1-01",
 "9SV-BAT18-BR2-1-02",
 "9SV-BAT18-BR2-1-03",
 "9SV-BAT18-BR2-1-04",
 "9SV-BAT18-BR2-2",
 "9SV-BAT18-BR2-3",
 "9SV-BAT18-BR2-3-04",
 "9SV-BAT18-BR3-1-01",
 "9SV-BAT18-BR3-2",
 "9SV-BAT18-BR3-3",
 "9SV-BAT18-BR3-3-01",
 "9SV-BAT4-BR_1-01",
 "9SV-BAT4-BR_1-02",
 "9SV-BAT4-BR_1-03",
 "9SV-BAT4-BR_2",
 "9SV-BAT4-BR_2-02",
 "9SV-BAT4-BR_2-03",
 "9SV-BAT4-BR_2-04",
 "9SV-BAT4-BR_2-05",
 "9SV-BAT4-BR_3-01",
 "9SV-BAT4-BR_3-02",
 "9SV-BAT4-BR_3-04",
 "battle_8099_s1_1-06",
 "battle_8099_s2_1-01",
 "battle_8099_s2_1-02",
 "battle_8099_s3_1-01",
 "battle_8099_s3_1-03",
 "battle_8099_s3_1-05",
 "battle_8099_s3_1-06",
 "battle_8099_s4_1-01",
 "battle_8099_s4_1-03",
 "battle_8099_s4_1-04",
 "battle_8099_s5_1-01",
 "battle_8099_s5_1-02",
 "battle_c_8106_1",
 "battle_c_8106_2",
 "battle_c_8106_3",
 "battle_s0_10710_4",
 "battle_s1_8106_1",
 "battle_s1_8106_1-02",
 "battle_s1_8106_2",
 "battle_s1_8106_2-02",
 "battle_s1_8173_1-00",
 "battle_s1_8173_1-3",
 "battle_s1_8173_2-2",
 "battle_s1_8173_2-4",
 "battle_s2_10215_1_3-02",
 "battle_s2_10215_1_4",
 "battle_s2_10215_1_4-01",
 "battle_s2_10215_1_4-02",
 "battle_s2_10215_1_6-02",
 "battle_s2_10316_1_1-01",
 "battle_s2_10401_1_1",
 "battle_s2_10401_1_2",
 "battle_s2_10508_1_1-01",
 "battle_s2_10508_1_2",
 "battle_s2_10508_1_2-01",
 "battle_s2_10508_1_3",
 "battle_s2_10702_1_1",
 "battle_s2_10710_1_1",
 "battle_s2_10710_1_1-01",
 "battle_s2_10710_1_2",
 "battle_s2_10710_1_2-01",
 "battle_s2_10915_1_2-01",
 "battle_s2_10915_1_2-03",
 "battle_s2_10915_1_2-04",
 "battle_s2_11009_2_2-02",
 "battle_s2_11017_1_1-01",
 "battle_s2_400035_4",
 "battle_s2_8106_2",
 "battle_s2_8173_3",
 "battle_s2_8173_3-02",
 "battle_s2_8173_3-08",
 "battle_s2_8173_3-09",
 "battle_s3_10211_1_4-02",
 "battle_s3_10215_1_2-02",
 "battle_s3_10215_1_3",
 "battle_s3_10314_1_1-01",
 "battle_s3_10401_1_1",
 "battle_s3_10401_1_2",
 "battle_s3_10508_1_1-01",
 "battle_s3_10508_1_1-02",
 "battle_s3_10508_1_2-01",
 "battle_s3_10508_1_2-02",
 "battle_s3_10508_1_3-02",
 "battle_s3_10508_1_3-03",
 "battle_s3_10508_1_4",
 "battle_s3_10508_1_4-03",
 "battle_s3_10508_1_5",
 "battle_s3_10701_1_2",
 "battle_s3_10701_1_3",
 "battle_s3_10701_1_4",
 "battle_s3_10701_1_6",
 "battle_s3_10710_1_1",
 "battle_s3_10710_1_1-01",
 "battle_s3_10710_large_2",
 "battle_s3_10710_large_3",
 "battle_s3_10915_1_1",
 "battle_s3_10915_1_2",
 "battle_s3_10915_1_2-03",
 "battle_s3_10915_1_3-01",
 "battle_s3_10915_1_3-03",
 "battle_s3_10915_1_5",
 "battle_s3_11001_1_2",
 "battle_s3_11216_1_4",
 "battle_s3_8106_2",
 "battle_s3_8106_2-01",
 "battle_s3_8106_2-02",
 "battle_s4_8106_1-02",
 "battle_s4_8106_2",
 "battle_s4_8106_2-01",
 "battle_s4_8173_1",
 "battle_s4_8173_1-01",
 "battle_s4_8173_1-03",
 "battle_s4_8173_1-04",
 "battle_s5_8106_2-01",
 "battle_s5_8173_1-01",
 "battle_special_10316_4_1",
 "battle_special_10316_4_1-01",
 "battle_special_10316_4_2-01",
 "battle_special_10316_4_5",
 "battle_special_10316_6_3",
 "battle_special_10915_1_1",
 "battle_special_10915_1_3",
 "battle_special_11017_3_1",
 "battle_special_11017_3_1-01",
 "battle_special_11017_3_2-01",
 "battle_special_11017_3_4",
 "battle_special_11017_5_4",
 "battle_special_11017_5_8",
 "battle_special_11216_4_2",
 "special_10_s2_1-01",
 "special_10_s2_1-02",
 "special_10_s2_2",
 "special_10_s2_2-01",
 "special_10_s2_3",
 "special_vergil_s2-04",
 "special_vergil_s2-1_1-02",
 "special_vergil_s2-1_1-04",
 "special_vergil_s2-1_2-02",
 "special_vergil_s3"
])
_PROFILES={
 "10101": [
  {
   "bundle": "54e6145e6b4d578205b469bc9c0bda74f0a10e237a0cb4c76bb11fe382bf480c",
   "name": "10101_YiSang_BaseAppearance",
   "pair": [
    "66375bc17bf6ffee452807b6c42d57b8",
    "a634a3f251ec118d611850286c0b0046"
   ],
   "voice": [
    [
     8,
     "battle_s2_10101_1_1"
    ],
    [
     8,
     "battle_s2_10101_1_2"
    ],
    [
     9,
     "battle_s3_10101_1_1"
    ],
    [
     9,
     "battle_s3_10101_1_2"
    ],
    [
     9,
     "battle_s3_10101_1_3"
    ],
    [
     9,
     "battle_s3_10101_1_4"
    ]
   ]
  }
 ],
 "10102": [
  {
   "bundle": "54e6145e6b4d578205b469bc9c0bda74f0a10e237a0cb4c76bb11fe382bf480c",
   "name": "10102_YiSang_7Appearance",
   "pair": [
    "66375bc17bf6ffee452807b6c42d57b8",
    "a634a3f251ec118d611850286c0b0046"
   ],
   "voice": [
    [
     8,
     "battle_s2_10102_1_1"
    ],
    [
     8,
     "battle_s2_10102_1_2"
    ],
    [
     9,
     "battle_s3_10102_1_1"
    ],
    [
     9,
     "battle_s3_10102_1_2"
    ]
   ]
  }
 ],
 "10103": [
  {
   "bundle": "54e6145e6b4d578205b469bc9c0bda74f0a10e237a0cb4c76bb11fe382bf480c",
   "name": "10103_Yisang_SwordGroupAppearance",
   "pair": [
    "66375bc17bf6ffee452807b6c42d57b8",
    "a634a3f251ec118d611850286c0b0046"
   ],
   "voice": [
    [
     7,
     "battle_s2_10103_1_1"
    ],
    [
     8,
     "battle_s2_10103_1_1"
    ],
    [
     8,
     "battle_s2_10103_1_3"
    ],
    [
     9,
     "battle_s2_10103_1_2"
    ],
    [
     9,
     "battle_s3_10103_1_1"
    ],
    [
     9,
     "battle_s3_10103_1_2"
    ]
   ]
  }
 ],
 "10104": [
  {
   "bundle": "ba282aac691ed29bb0841b31a6be4795e006d149a23ec7f909e313b542001722",
   "name": "10104_YiSang_SpicebushFlowerAppearance",
   "pair": [
    "2db4b2b3d700381ac964fe5fb4310cf4",
    "74c3d392e271e2b989847a04b8633140"
   ],
   "voice": [
    [
     7,
     "battle_s2_10104_1_1-01"
    ],
    [
     7,
     "battle_s2_10104_1_1-02"
    ],
    [
     7,
     "battle_s2_10104_1_1-03"
    ],
    [
     8,
     "battle_s2_10104_1_1"
    ],
    [
     8,
     "battle_s2_10104_1_2"
    ],
    [
     8,
     "battle_s2_10104_1_3"
    ],
    [
     8,
     "battle_s2_10104_1_4-02"
    ],
    [
     9,
     "battle_s3_10104_1_2"
    ],
    [
     9,
     "battle_s3_10104_1_2_1"
    ],
    [
     9,
     "battle_s3_10104_1_3"
    ],
    [
     9,
     "battle_s3_10104_1_4"
    ]
   ]
  }
 ],
 "10105": [
  {
   "bundle": "0c9991b77a43eeed973b9fa5484433096b04c2d41dd39911f3c19e52808caf15",
   "name": "10105_Yisang_RainAppearance",
   "pair": [
    "06867b9497eda95911a5a2036d2dcf0f",
    "9684625aa7ea9463cf6904e8d4febeea"
   ],
   "voice": [
    [
     7,
     "battle_s2,3_10105_1_2"
    ],
    [
     7,
     "battle_s2,3_10105_1_2-02"
    ],
    [
     8,
     "battle_s2,3_10105_1_3-02"
    ],
    [
     9,
     "battle_s2,3_10105_1_1"
    ],
    [
     9,
     "battle_s2,3_10105_1_2-03"
    ]
   ]
  }
 ],
 "10106": [
  {
   "bundle": "676e63cf6a20699e308c21b75cdc79dd0c010c03632a23add67b197cca08604f",
   "name": "10106_Yisang_WCorpAppearance",
   "pair": [
    "c34a22dd105d6f265524d1b75f28c590",
    "f0358e068ce5c0e395060fcdecd3591f"
   ],
   "voice": [
    [
     7,
     "battle_s2_10106_1_2-01"
    ],
    [
     8,
     "battle_s2_10106_1_1"
    ],
    [
     8,
     "battle_s2_10106_1_2"
    ],
    [
     9,
     "battle_s2_10106_1_2-03"
    ],
    [
     9,
     "battle_s3_10106_1_1"
    ],
    [
     9,
     "battle_s3_10106_1_3"
    ],
    [
     10,
     "battle_s2_10106_1_2-03"
    ],
    [
     10,
     "battle_s3_10106_1_3"
    ]
   ]
  }
 ],
 "10107": [
  {
   "bundle": "ad3545a608715b49c6767485f107d9cc20af7a656a2825395134a6da93599f42",
   "name": "10107_Yisang_StarbuckAppearance",
   "pair": [
    "5488d063f01f02361acb6bc2285cc069",
    "1bf962d8b061feef552da5ab10f8444d"
   ],
   "voice": [
    [
     7,
     "battle_s0_10107"
    ],
    [
     7,
     "battle_s0_10107_04"
    ],
    [
     8,
     "battle_s0_10107_01"
    ],
    [
     8,
     "battle_s0_10107_02"
    ],
    [
     9,
     "battle_s0_10107_05"
    ],
    [
     9,
     "battle_s0_10107_07"
    ],
    [
     17,
     "battle_s0_10107_06"
    ]
   ]
  }
 ],
 "10108": [
  {
   "bundle": "324cb1f0a55add2c73d45cf6ae6684a8d7cc1a33b2469da19171b155c6f61b46",
   "name": "10108_YiSang_DieciAppearance",
   "pair": [
    "66a9dc28876a409a330115b9a25a7a87",
    "55fb31af6b2fc8425eb460c772917271"
   ],
   "voice": [
    [
     7,
     "battle_s2_10108_1_1-03"
    ],
    [
     7,
     "battle_s2_10108_1_2-02"
    ],
    [
     8,
     "battle_s2_10108_1_1-05"
    ],
    [
     8,
     "battle_s2_10108_1_2-02"
    ],
    [
     9,
     "battle_s3_10108_1_1-03"
    ],
    [
     9,
     "battle_s3_10108_1_2-02"
    ],
    [
     9,
     "battle_s3_10108_1_3-02"
    ],
    [
     9,
     "battle_s3_10108_1_3-03"
    ],
    [
     9,
     "battle_s3_10108_1_3-04"
    ],
    [
     17,
     "battle_s3_10108_1_1-04"
    ]
   ]
  }
 ],
 "10109": [
  {
   "bundle": "67cb89f9bb5075fcba6aae14f1ac3fab41e83f190c82be04dac8e36bc9b2a92b",
   "name": "10109_Yisang_RingFingerAppearance",
   "pair": [
    "430bf5eb51acb7b68526380dcdac0708",
    "3195b1d444c0fd2a4458da50ccc0c438"
   ],
   "voice": [
    [
     7,
     "battle_s2_10109_1_3"
    ],
    [
     7,
     "battle_s3_10109_1_3-01"
    ],
    [
     8,
     "battle_s2_10109_1_3-01"
    ],
    [
     8,
     "battle_s3_10109_1_1-02"
    ],
    [
     9,
     "battle_s2_10109_1_3-02"
    ],
    [
     9,
     "battle_s2_10109_1_3-03"
    ],
    [
     9,
     "battle_s3_10109_1_3-03"
    ],
    [
     9,
     "battle_s3_10109_1_4-7"
    ],
    [
     17,
     "battle_s3_10109_1_2-02"
    ],
    [
     17,
     "battle_s3_10109_1_3-02"
    ]
   ]
  }
 ],
 "10110": [
  {
   "bundle": "705be75e7984f4b0fde344daa512f73d795dd50f20fc1a8c8518e6e91d37b4c1",
   "name": "10110_Yisang_DeadButterflyAppearance",
   "pair": [
    "32e38d0a8afc93c2b87bfaf43475e293",
    "b5f431fca27cbd82c51e0fd21cc73337"
   ],
   "voice": [
    [
     7,
     "battle_s2_10110_1_1"
    ],
    [
     7,
     "battle_s2_10110_1_1-01"
    ],
    [
     8,
     "battle_s3_10110_1_2-02"
    ],
    [
     9,
     "battle_s2_10110_1_3-01"
    ],
    [
     9,
     "battle_s3_10110_1_2"
    ],
    [
     9,
     "battle_s3_10110_1_3"
    ],
    [
     9,
     "battle_s3_10110_1_3-01"
    ],
    [
     9,
     "battle_s3_10110_1_txt"
    ],
    [
     15,
     "battle_s2_10110_1_3-01"
    ],
    [
     15,
     "battle_s3_10110_1_3-01"
    ],
    [
     15,
     "battle_s3_10110_1_txt"
    ],
    [
     16,
     "battle_s2_10110_1_3-01"
    ],
    [
     17,
     "battle_s2_10110_1_2"
    ],
    [
     19,
     "battle_s3_10110_1_1-01"
    ],
    [
     20,
     "battle_s2_10110_1_3-01"
    ],
    [
     37,
     "battle_s3_10110_1_2-02"
    ]
   ]
  }
 ],
 "10111": [
  {
   "bundle": "e6479e9c1c88997c3d272ce2a3927a2801a8781d7f339a81986c9ba6d97d2614",
   "name": "10111_Yisang_FairyLanternAppearance",
   "pair": [
    "d3cffbdb8dbfe6bfe36eb3741d66f691",
    "3dfbce82bbf792b06fa561bc0874dbe7"
   ],
   "voice": [
    [
     7,
     "battle_s2_10111_1_2-01"
    ],
    [
     7,
     "battle_s3_10111_1_2-03"
    ],
    [
     8,
     "battle_s2_10111_1_1-02"
    ],
    [
     9,
     "battle_s2_10111_1_1-01"
    ],
    [
     9,
     "battle_s3_10111_1_2-03"
    ],
    [
     9,
     "battle_s3_10111_1_3"
    ],
    [
     17,
     "battle_s3_10111_1_1-06"
    ]
   ]
  }
 ],
 "10112": [
  {
   "bundle": "ab92ecb9860924bd28bb7c94c36714ad117fca0eea66f167893d2ceff925c97c",
   "name": "10112_Yisang_LiuAppearance",
   "pair": [
    "e6ea42f887c7d8de771cd8879bdebd60",
    "e63446b77a6b14cfef3c8a7f1e3a722c"
   ],
   "voice": [
    [
     7,
     "battle_s2_10112_1_1"
    ],
    [
     7,
     "battle_s2_10112_1_2"
    ],
    [
     8,
     "battle_s2_10112_1_1-02"
    ],
    [
     8,
     "battle_s2_10112_1_2-01"
    ],
    [
     8,
     "battle_s2_10112_1_2-02"
    ],
    [
     9,
     "battle_s3_10112_1_1-03"
    ],
    [
     9,
     "battle_s3_10112_1_3-02"
    ],
    [
     10,
     "battle_s2_10112_1_1-02"
    ],
    [
     10,
     "battle_s2_10112_1_1-03"
    ],
    [
     10,
     "battle_s3_10112_1_2-02"
    ],
    [
     17,
     "battle_s2_10112_1_1-01"
    ],
    [
     17,
     "battle_s2_10112_1_1-02"
    ]
   ]
  }
 ],
 "10113": [
  {
   "bundle": "bf78dd030c110b00f78c4387a9f1b285b2fe093ca0a8d6b31d372a65e2d7890a",
   "name": "10113_YiSang_DerSchutzeAppearance",
   "pair": [
    "ea4df2a967bacb22ed60d851d6b933fa",
    "8b4afa8e5bbb8b8cabc3f8407829a1cc"
   ],
   "voice": [
    [
     7,
     "battle_s2_10113_1_1-02"
    ],
    [
     7,
     "battle_s2_10113_1_2-02"
    ],
    [
     8,
     "battle_s2_10113_1_2"
    ],
    [
     8,
     "battle_s3_10113_1_2"
    ],
    [
     9,
     "battle_s3_10113_1_3"
    ],
    [
     9,
     "battle_s4_10113_1_0-04"
    ],
    [
     9,
     "battle_s4_10113_1_0-05"
    ],
    [
     10,
     "battle_s2_10113_1_2"
    ],
    [
     10,
     "battle_s3_10113_1_2"
    ],
    [
     11,
     "battle_s3_10113_1_3"
    ],
    [
     11,
     "battle_s4_10113_1_0-04"
    ],
    [
     12,
     "battle_s4_10113_1_0-04"
    ],
    [
     12,
     "battle_special_10412_2"
    ],
    [
     12,
     "battle_special_10412_2-01"
    ],
    [
     13,
     "battle_s4_10113_1_0-04"
    ],
    [
     13,
     "battle_special_10412_2"
    ],
    [
     13,
     "battle_special_10412_2-01"
    ],
    [
     17,
     "battle_s2_10113_1_2"
    ],
    [
     17,
     "battle_s2_10113_1_2-02"
    ],
    [
     37,
     "battle_s2_10113_1_1-01"
    ],
    [
     37,
     "battle_s2_10113_1_2-02"
    ],
    [
     37,
     "battle_s3_10113_1_2-01"
    ]
   ]
  }
 ],
 "10114": [
  {
   "bundle": "130c09fbef80298138ec891b32cc464e9c04d2297ccbff442b4c3c4e1b352bde",
   "name": "10114_Yisang_Heishou_WuAppearance",
   "pair": [
    "542073e7a35cf28f05bc85f4dbf6a099",
    "7097e2c2236e71ec27fc69fa8d018628"
   ],
   "voice": [
    [
     7,
     "battle_s2_10114_1_1-01"
    ],
    [
     7,
     "battle_s2_10114_1_4"
    ],
    [
     8,
     "battle_s2_10114_1_2-02"
    ],
    [
     8,
     "battle_s2_10114_1_4-01"
    ],
    [
     9,
     "battle_s2_10114_1_3-02"
    ],
    [
     9,
     "battle_s3_10114_1_1"
    ],
    [
     9,
     "battle_s3_10114_1_2"
    ],
    [
     9,
     "battle_s3_10114_1_3"
    ],
    [
     10,
     "battle_s2_10114_1_3-02"
    ],
    [
     10,
     "battle_s3_10114_1_1-01"
    ],
    [
     10,
     "battle_s3_10114_1_2-01"
    ],
    [
     10,
     "battle_s3_10114_1_3-01"
    ],
    [
     10,
     "battle_s3_10114_1_4"
    ],
    [
     17,
     "battle_s2_10114_1_1-02"
    ],
    [
     17,
     "battle_s2_10114_1_2"
    ],
    [
     37,
     "battle_s2_10114_1_2-01"
    ],
    [
     37,
     "battle_s2_10114_1_3"
    ]
   ]
  }
 ],
 "10115": [
  {
   "bundle": "933513db7eff6cde6497ffee40acc06ce4a71b19b56cb3e0df756966b4b5d942",
   "name": "10115_YiSang_Index_FatherAppearance",
   "pair": [
    "56fa6a86fb5194e55948325f410fea8c",
    "3f187b554fb13ec9003785286e7f88d6"
   ],
   "voice": [
    [
     7,
     "battle_s1_10115_1_1"
    ],
    [
     7,
     "battle_s1_10115_1_1-01"
    ],
    [
     7,
     "battle_s2_10115_1_1-03"
    ],
    [
     8,
     "battle_s1_10115_1_1-04"
    ],
    [
     8,
     "battle_s1_10115_1_2-01"
    ],
    [
     8,
     "battle_s1_10115_1_2-02"
    ],
    [
     9,
     "battle_s1_10115_1_2-01"
    ],
    [
     9,
     "battle_s1_10115_1_3-01"
    ],
    [
     9,
     "battle_s1_10115_1_3-02"
    ],
    [
     9,
     "battle_s2_10115_1_1-05"
    ],
    [
     10,
     "battle_s2_10115_1_1-03"
    ],
    [
     10,
     "battle_s2_10115_1_3-07"
    ],
    [
     10,
     "battle_s2_10115_1_3-08"
    ],
    [
     11,
     "battle_s2_10115_1_3"
    ],
    [
     11,
     "battle_s3_10115_1_1-01"
    ],
    [
     11,
     "battle_s3_10115_1_2"
    ],
    [
     12,
     "battle_s2_10115_1_3-01"
    ],
    [
     12,
     "battle_s3_10115_1_1-02"
    ],
    [
     12,
     "battle_s3_10115_1_2-02"
    ],
    [
     13,
     "battle_s1_10115_1_1-04"
    ],
    [
     13,
     "battle_s1_10115_1_2-01"
    ],
    [
     13,
     "battle_s1_10115_1_2-02"
    ],
    [
     14,
     "battle_s1_10115_1_1-01"
    ],
    [
     14,
     "battle_s2_10115_1_1-05"
    ],
    [
     14,
     "battle_s2_10115_1_3"
    ],
    [
     15,
     "battle_s1_10115_1_2-01"
    ],
    [
     15,
     "battle_s1_10115_1_3-01"
    ],
    [
     15,
     "battle_s1_10115_1_3-02"
    ],
    [
     15,
     "battle_s2_10115_1_1-05"
    ],
    [
     16,
     "battle_s3_10115_1_6"
    ],
    [
     16,
     "battle_special_10115_16-2"
    ],
    [
     20,
     "battle_s1_10115_1_1-01"
    ],
    [
     20,
     "battle_s2_10115_1_1-03"
    ],
    [
     21,
     "battle_s1_10115_1_1-01"
    ],
    [
     21,
     "battle_s2_10115_1_1-03"
    ],
    [
     32,
     "battle_s1_10115_1_2-01"
    ],
    [
     32,
     "battle_s1_10115_1_2-02"
    ],
    [
     33,
     "battle_s1_10115_1_3"
    ],
    [
     33,
     "battle_s2_10115_1_1-05"
    ],
    [
     33,
     "battle_s2_10115_1_1-06"
    ]
   ]
  }
 ],
 "10116": [
  {
   "bundle": "856d90bc3f064ffd15d61b7c988c6e57c1ba414e5fe70165b71cd0c230aca003",
   "name": "10116_Yisang_LostPassangerAppearance",
   "pair": [
    "e6e6e20ddbc9027d2fc5c02861830613",
    "1f52bb8c1d4d4df679221127d8311fb9"
   ],
   "voice": [
    [
     7,
     "battle_s2_10116_1_2_1-01"
    ],
    [
     7,
     "battle_s2_10116_1_2_1-06"
    ],
    [
     8,
     "battle_s2_10116_1_2_2-01"
    ],
    [
     8,
     "battle_s2_10116_1_2_2-03"
    ],
    [
     9,
     "battle_s2_10116_1_2_4-06"
    ],
    [
     9,
     "battle_s3_10116_1_1"
    ],
    [
     9,
     "battle_s3_10116_1_2"
    ],
    [
     10,
     "battle_s2_10116_1_2_2-04"
    ],
    [
     10,
     "battle_s2_10116_1_2_3-06"
    ],
    [
     10,
     "battle_s2_10116_1_2_4-06"
    ],
    [
     10,
     "battle_special_10116_2"
    ],
    [
     17,
     "battle_s2_10116_1_2_1-02"
    ],
    [
     17,
     "battle_s2_10116_1_2_1-06"
    ],
    [
     17,
     "battle_s2_10116_1_2_2-05"
    ],
    [
     37,
     "battle_s2_10116_1_2_1-03"
    ],
    [
     37,
     "battle_s2_10116_1_2_4-04"
    ]
   ]
  }
 ],
 "10117": [
  {
   "bundle": "694efd236cf6a9db1dc47e9a31d26d34e6c4ff5f8672016c68d24ade6e49aaff",
   "name": "10117_Yisang_LeNoir_ControllerAppearance",
   "pair": [
    "1fd7995030d669e5cc6ab5630a0d2574",
    "bb549e797c1f195a4a79512bc4d05fed"
   ],
   "voice": [
    [
     7,
     "battle_s1_10117_1_1"
    ],
    [
     7,
     "battle_s1_10117_1_1-03"
    ],
    [
     7,
     "battle_s1_10117_1_2"
    ],
    [
     8,
     "battle_s2_10117_1_1"
    ],
    [
     8,
     "battle_s2_10117_1_2-01"
    ],
    [
     8,
     "battle_s2_10117_1_3-01"
    ],
    [
     9,
     "battle_s1_10117_1_3"
    ],
    [
     9,
     "battle_s3_10117_1_1"
    ],
    [
     9,
     "battle_s3_10117_1_2"
    ],
    [
     9,
     "battle_s3_10117_1_3"
    ],
    [
     10,
     "battle_special_10117_1_1"
    ],
    [
     10,
     "battle_special_10117_1_2"
    ],
    [
     10,
     "battle_special_10117_1_4"
    ],
    [
     17,
     "battle_s1_10117_1_2-02"
    ],
    [
     17,
     "battle_s1_10117_1_3-02"
    ],
    [
     17,
     "battle_s2_10117_1_2-02"
    ],
    [
     37,
     "battle_s2_10117_1_2"
    ],
    [
     37,
     "battle_s2_10117_1_3-03"
    ]
   ]
  }
 ],
 "10201": [
  {
   "bundle": "cafdce3a1e959ec8194fc3af58eaba726f7818fdd82ce423e5271399f5044544",
   "name": "10201_Faust_BaseAppearance",
   "pair": [
    "5fdfaf6651f71db13d09e20f4dbe1e19",
    "7a7ee122660f2d3b3e536c92653c00c5"
   ],
   "voice": [
    [
     8,
     "battle_s2_10201_1"
    ],
    [
     8,
     "battle_s3_10201_1"
    ],
    [
     9,
     "battle_s2_10201_1"
    ],
    [
     9,
     "battle_s3_10201_1"
    ]
   ]
  }
 ],
 "10202": [
  {
   "bundle": "cafdce3a1e959ec8194fc3af58eaba726f7818fdd82ce423e5271399f5044544",
   "name": "10202_Faust_WAppearance",
   "pair": [
    "5fdfaf6651f71db13d09e20f4dbe1e19",
    "7a7ee122660f2d3b3e536c92653c00c5"
   ],
   "voice": [
    [
     8,
     "battle_s2_10202_1_1"
    ],
    [
     8,
     "battle_s2_10202_1_2"
    ],
    [
     9,
     "battle_s3_10202_1_1"
    ],
    [
     9,
     "battle_s3_10202_1_2"
    ],
    [
     9,
     "battle_s3_10202_1_3"
    ]
   ]
  }
 ],
 "10203": [
  {
   "bundle": "cafdce3a1e959ec8194fc3af58eaba726f7818fdd82ce423e5271399f5044544",
   "name": "10203_Faust_YuriAppearance",
   "pair": [
    "5fdfaf6651f71db13d09e20f4dbe1e19",
    "7a7ee122660f2d3b3e536c92653c00c5"
   ],
   "voice": [
    [
     8,
     "battle_s2_10203_1_1"
    ],
    [
     8,
     "battle_s3_10203_1_1"
    ],
    [
     8,
     "battle_s3_10203_1_2"
    ],
    [
     9,
     "battle_s2_10203_1_1"
    ],
    [
     9,
     "battle_s3_10203_1_2"
    ],
    [
     9,
     "battle_s3_10203_1_3"
    ]
   ]
  }
 ],
 "10204": [
  {
   "bundle": "1c288edd7234e8e5d0ec519deb2d28292ed9838d8dcb9ca73f57f3baea009563",
   "name": "10204_Faust_CromerAppearance",
   "pair": [
    "15ad918cdd13669dca148334ecca4686",
    "02ec33c6a845ad145b7c5b6c48739715"
   ],
   "voice": [
    [
     8,
     "battle_s2_10204_1_1"
    ],
    [
     8,
     "battle_s2_10204_1_2"
    ],
    [
     8,
     "battle_s2_10204_1_3"
    ],
    [
     9,
     "battle_s3_10204_1_1"
    ],
    [
     9,
     "battle_s3_10204_1_2"
    ]
   ]
  }
 ],
 "10205": [
  {
   "bundle": "d2a0c2ec650ccbb7490ec92c7a2146d9513b323cdbed7160320b5062103dc74e",
   "name": "10205_Faust_ZweiAppearance",
   "pair": [
    "cd328fb56bc546299b2353f14e79d157",
    "d7a639c997e0db652200587dfbfd8505"
   ],
   "voice": [
    [
     7,
     "battle_s2_10205_1_2-01"
    ],
    [
     7,
     "battle_s3_10205_1_2-01"
    ],
    [
     8,
     "battle_s2_10205_1_1"
    ],
    [
     8,
     "battle_s2_10205_1_2"
    ],
    [
     8,
     "battle_s2_10205_1_3"
    ],
    [
     9,
     "battle_s3_10205_1_1"
    ],
    [
     9,
     "battle_s3_10205_1_2"
    ],
    [
     9,
     "battle_s3_10205_1_3-01"
    ]
   ]
  }
 ],
 "10206": [
  {
   "bundle": "d725b91adfb4c63177219b9ffaad09c717924bd460a544ad92600ba0e0e47d55",
   "name": "10206_Faust_SevenAppearance",
   "pair": [
    "a2637e20c43c34ba623d452b675bff27",
    "5d181ff533b88564bd65a5cee49736c1"
   ],
   "voice": [
    [
     7,
     "battle_s2_10206_1_1-03"
    ],
    [
     8,
     "battle_s2_10206_1_1-01"
    ],
    [
     8,
     "battle_s2_10206_1_1-04"
    ],
    [
     8,
     "battle_s2_10206_1_1-07"
    ],
    [
     9,
     "battle_s3_10206_1_1"
    ],
    [
     9,
     "battle_s3_10206_1_2"
    ]
   ]
  }
 ],
 "10207": [
  {
   "bundle": "3345ad8b43f600a3254f40a5afa9c9e5f1940a9909b9cede91dbc41263f25c44",
   "name": "10207_Faust_ForsakenMurderer_LOBAppearance",
   "pair": [
    "e0398eb4a35ae7c93c29f96cf8a37d6d",
    "aaa8266bca69ccf3e43d2bafa2c517c2"
   ],
   "voice": [
    [
     7,
     "battle_s2_10207_1_2"
    ],
    [
     8,
     "battle_s2_10207_1_1-01"
    ],
    [
     8,
     "battle_s2_10207_1_3-02"
    ],
    [
     8,
     "battle_s2_10207_1_3-03"
    ],
    [
     9,
     "battle_s2_10207_1_3-01"
    ],
    [
     9,
     "battle_s3_10207_1_1-01"
    ],
    [
     9,
     "battle_s3_10207_1_3-01"
    ],
    [
     9,
     "battle_s3_10207_1_3-02"
    ],
    [
     9,
     "battle_s3_10207_1_4-01"
    ],
    [
     17,
     "battle_s2_10207_1_3-03"
    ]
   ]
  }
 ],
 "10208": [
  {
   "bundle": "dc5731e58de2681abe82dfe22c90fd918c8ca7c69aa2da68b48f8f610c9e6300",
   "name": "10208_Faust_SwordGroupAppearance",
   "pair": [
    "d2d7b443cf00317c62319da5c266c737",
    "d9a0e9bb81018469be8b3a610c392a15"
   ],
   "voice": [
    [
     7,
     "battle_s2_10208_1_1"
    ],
    [
     7,
     "battle_s2_10208_1_2"
    ],
    [
     8,
     "battle_s2_10208_1_1-03"
    ],
    [
     8,
     "battle_s3_10208_1_1-01"
    ],
    [
     9,
     "battle_s3_10208_1_1"
    ],
    [
     9,
     "battle_s3_10208_1_1-03"
    ],
    [
     9,
     "battle_s3_10208_1_3"
    ],
    [
     17,
     "battle_s3_10208_1_2-01"
    ]
   ]
  }
 ],
 "10209": [
  {
   "bundle": "98c8333e03166a8b522b9060183e946f2be1cc39a1606c273af28cbb77287874",
   "name": "10209_Faust_ButlerAppearance",
   "pair": [
    "652d71ee69def6d2216276d84ade1d82",
    "e7ea1c2c42175afb4e9f652a7a344c36"
   ],
   "voice": [
    [
     7,
     "battle_s2_10209_1_1_1-01"
    ],
    [
     7,
     "battle_s2_10209_1_1_2-01"
    ],
    [
     8,
     "battle_s2_10209_1_1_1-02"
    ],
    [
     8,
     "battle_s2_10209_1_1_2-02"
    ],
    [
     9,
     "battle_s3_10209_1_1_1-01"
    ],
    [
     9,
     "battle_s3_10209_1_1_3-02"
    ],
    [
     9,
     "battle_s3_10209_1_3_1-02"
    ],
    [
     17,
     "battle_s3_10209_1_3_2-01"
    ]
   ]
  }
 ],
 "10210": [
  {
   "bundle": "407bf4138a1c521aa522a66b77e4956c3569f6e3cd4cc3614e0a5403bc40fb81",
   "name": "10210_Faust_CyborgFixerAppearance",
   "pair": [
    "2da96d05381cd2d0b2624f79afea0f54",
    "234e401f0861ee9762625e86c4d34f95"
   ],
   "voice": [
    [
     7,
     "battle_s2_10210_1_1"
    ],
    [
     7,
     "battle_s2_10210_1_2-02"
    ],
    [
     8,
     "battle_s2_10210_1_1-03"
    ],
    [
     8,
     "battle_s3_10210_1_6-01"
    ],
    [
     9,
     "battle_s3_10210_1_2"
    ],
    [
     9,
     "battle_s3_10210_1_2-02"
    ],
    [
     9,
     "battle_s3_10210_1_3"
    ],
    [
     9,
     "battle_s3_10210_1_6-02"
    ],
    [
     9,
     "battle_s3_10210_1_6-03"
    ],
    [
     9,
     "battle_s3_10210_1_txt"
    ],
    [
     17,
     "battle_s3_10210_1_4"
    ]
   ]
  }
 ],
 "10211": [
  {
   "bundle": "6c65473e9c39e5af83a66d656fa3f7b542597baa1c009099f64a75e52636920c",
   "name": "10211_Faust_FireMothAppearance",
   "pair": [
    "9e25fb89b7a4f7287323a13a97bcc9d0",
    "087aeee61c15dc984ce1e60774cb3df3"
   ],
   "voice": [
    [
     7,
     "battle_s2_10211_1_1-01"
    ],
    [
     8,
     "battle_s2_10211_1_1"
    ],
    [
     8,
     "battle_s2_10211_1_2"
    ],
    [
     8,
     "battle_s2_10211_1_2-01"
    ],
    [
     8,
     "battle_s2_10211_1_3"
    ],
    [
     9,
     "battle_s3_10211_0-1"
    ],
    [
     9,
     "battle_s3_10211_1-00"
    ],
    [
     9,
     "battle_s3_10211_1-01"
    ],
    [
     9,
     "battle_s3_10211_1_1"
    ],
    [
     10,
     "battle_s2_10211_1_2-01"
    ],
    [
     10,
     "battle_s3_10211_0"
    ],
    [
     10,
     "battle_s3_10211_1-01"
    ],
    [
     10,
     "battle_s3_10211_1_2-01"
    ],
    [
     11,
     "battle_s2_10211_1_2-02"
    ],
    [
     11,
     "battle_s3_10211_1-00"
    ],
    [
     11,
     "battle_s3_10211_1_1-02"
    ],
    [
     11,
     "battle_s3_10211_1_2-02"
    ],
    [
     12,
     "battle_s3_10211_1_3-02"
    ],
    [
     12,
     "battle_s3_10211_1_4-02"
    ],
    [
     17,
     "battle_s2_10211_1_1"
    ],
    [
     17,
     "battle_s2_10211_1_2-01"
    ],
    [
     17,
     "battle_s2_10211_1_2-02"
    ]
   ]
  }
 ],
 "10212": [
  {
   "bundle": "9f69657a5102ceb985786edc019515c137cb8307ef8b289c3a875f2ec1741e76",
   "name": "10212_Faust_Heishou_JaroAppearance",
   "pair": [
    "95f3333849810fc76bb2b475d93f8172",
    "947cc4dac20d9375272acb15b024fa94"
   ],
   "voice": [
    [
     7,
     "battle_s2_10212_1_1"
    ],
    [
     7,
     "battle_s2_10212_1_2-01"
    ],
    [
     7,
     "battle_s2_10212_1_2-04"
    ],
    [
     8,
     "battle_s2_10212_1_1-03"
    ],
    [
     8,
     "battle_s2_10212_1_1-06"
    ],
    [
     8,
     "battle_s2_10212_1_2-03"
    ],
    [
     8,
     "battle_s2_10212_1_2-04"
    ],
    [
     9,
     "battle_s2_10212_1_1"
    ],
    [
     9,
     "battle_s2_10212_1_1-03"
    ],
    [
     9,
     "battle_s2_10212_1_1-05"
    ],
    [
     9,
     "battle_s2_10212_1_1-06"
    ],
    [
     9,
     "battle_s2_10212_1_2-01"
    ],
    [
     9,
     "battle_s3_10212_1_2"
    ],
    [
     9,
     "battle_s3_10212_1_2-01"
    ],
    [
     10,
     "battle_s2_10212_1_1-03"
    ],
    [
     10,
     "battle_s2_10212_1_1-05"
    ],
    [
     10,
     "battle_s2_10212_1_1-06"
    ],
    [
     10,
     "battle_s2_10212_1_2-01"
    ],
    [
     10,
     "battle_s2_10212_1_2-03"
    ],
    [
     10,
     "battle_s3_10212_1_2"
    ],
    [
     10,
     "battle_s3_10212_1_2-01"
    ],
    [
     11,
     "battle_s2_10212_1_1"
    ],
    [
     11,
     "battle_s2_10212_1_2-03"
    ],
    [
     11,
     "battle_s2_10212_1_2-04"
    ],
    [
     12,
     "battle_s2_10212_1_1"
    ],
    [
     12,
     "battle_s2_10212_1_2-03"
    ],
    [
     17,
     "battle_s2_10212_1_2-01"
    ],
    [
     17,
     "battle_s2_10212_1_2-04"
    ],
    [
     17,
     "battle_s2_10212_1_2-06"
    ],
    [
     37,
     "battle_s2_10212_1_1"
    ],
    [
     37,
     "battle_s2_10212_1_2-03"
    ]
   ]
  }
 ],
 "10213": [
  {
   "bundle": "b54fb377df57f54204c0a9c1df2fa24e82a77bc6a34f7ea6b533e41c55b9a5c9",
   "name": "10213_Faust_Shi_EastAppearance",
   "pair": [
    "98cd8552ee2884c88e17762724979062",
    "26e5157c42c453f9bb730c1406ed2a28"
   ],
   "voice": [
    [
     7,
     "battle_s2_10213_1_1-01"
    ],
    [
     7,
     "battle_s3_10213_1_1-03"
    ],
    [
     8,
     "battle_s2_10213_1_2-03"
    ],
    [
     8,
     "battle_s3_10213_1_2-01"
    ],
    [
     9,
     "battle_s3_10213_1_1"
    ],
    [
     9,
     "battle_s3_10213_1_1-02"
    ],
    [
     9,
     "battle_s3_10213_1_3-02"
    ],
    [
     9,
     "battle_s3_10213_1_4"
    ],
    [
     10,
     "battle_s4_10213_1_1-01"
    ],
    [
     10,
     "battle_s4_10213_1_2"
    ],
    [
     11,
     "battle_special_10213_1"
    ],
    [
     17,
     "battle_s2_10213_1_1-01"
    ],
    [
     17,
     "battle_s2_10213_1_1-03"
    ],
    [
     17,
     "battle_s3_10213_1_1-01"
    ]
   ]
  }
 ],
 "10214": [
  {
   "bundle": "ba58f5381ef087d0f710d7729f36c19ad0a2f23ecffb273dfd75a10cffadf1c5",
   "name": "10214_Faust_IndexFinger_ProselyteAppearance",
   "pair": [
    "7cd19f91be61d16f47fe70786baa7c56",
    "dfcbfbb0de61352b743d8a12d44e349d"
   ],
   "voice": [
    [
     7,
     "battle_s2_10214_1_1"
    ],
    [
     7,
     "battle_s2_10214_1_2-04"
    ],
    [
     8,
     "battle_s2_10214_1_1-01"
    ],
    [
     8,
     "battle_s2_10214_1_3-03"
    ],
    [
     8,
     "battle_s3_10214_1_2-02"
    ],
    [
     9,
     "battle_s3_10214_1_2-02"
    ],
    [
     9,
     "battle_s3_10214_1_3-02"
    ],
    [
     9,
     "battle_s3_10214_1_4-02"
    ],
    [
     9,
     "battle_special_10214_4"
    ],
    [
     10,
     "battle_s2_10214_1_2-04"
    ],
    [
     10,
     "battle_s3_10214_1_1-01"
    ],
    [
     10,
     "battle_s3_10214_1_3"
    ],
    [
     17,
     "battle_s2_10214_1_1-01"
    ],
    [
     17,
     "battle_s2_10214_1_2-04"
    ],
    [
     17,
     "battle_s2_10214_1_3-03"
    ],
    [
     37,
     "battle_s3_10214_1_2-02"
    ]
   ]
  }
 ],
 "10215": [
  {
   "bundle": "a8277bbec629a331c493a0026ac1d3e5680d0b76b62826ca90abf3cb3892005f",
   "name": "10215_Faust_Ring_DiscipleAppearance",
   "pair": [
    "1189a7095a52d042323676f77870f80c",
    "1fd37c6fb45119b59a5aaefc89556db3"
   ],
   "voice": [
    [
     7,
     "battle_s2_10215_1_4-01"
    ],
    [
     7,
     "battle_s2_10215_1_5-01"
    ],
    [
     7,
     "battle_s3_10215_1_3"
    ],
    [
     8,
     "battle_s2_10215_1_4"
    ],
    [
     8,
     "battle_s2_10215_1_6-01"
    ],
    [
     8,
     "battle_s3_10215_1_2-01"
    ],
    [
     9,
     "battle_s2_10215_1_4-02"
    ],
    [
     9,
     "battle_s2_10215_1_6-02"
    ],
    [
     9,
     "battle_s3_10215_1_2-02"
    ],
    [
     9,
     "battle_s3_10215_1_3-03"
    ],
    [
     17,
     "battle_s2_10215_1_3-02"
    ],
    [
     17,
     "battle_s2_10215_1_5"
    ],
    [
     37,
     "battle_s2_10215_1_6-02"
    ]
   ]
  },
  {
   "bundle": "a8277bbec629a331c493a0026ac1d3e5680d0b76b62826ca90abf3cb3892005f",
   "name": "10215_Faust_Ring_Disciple_CastOffAppearance",
   "pair": [
    "1189a7095a52d042323676f77870f80c",
    "1fd37c6fb45119b59a5aaefc89556db3"
   ],
   "voice": [
    [
     7,
     "battle_s2_10215_1_4-01"
    ],
    [
     7,
     "battle_s3_10215_1_3"
    ],
    [
     8,
     "battle_s2_10215_1_1"
    ],
    [
     8,
     "battle_s2_10215_1_4"
    ],
    [
     8,
     "battle_s2_10215_1_4-02"
    ],
    [
     8,
     "battle_s3_10215_1_2-02"
    ],
    [
     9,
     "battle_s3_10215_1_1"
    ],
    [
     9,
     "battle_s3_10215_1_3-01"
    ],
    [
     10,
     "battle_special_10215_2"
    ],
    [
     17,
     "battle_s2_10215_1_3-02"
    ],
    [
     17,
     "battle_s3_10215_1_3"
    ],
    [
     37,
     "battle_s2_10215_1_6-02"
    ]
   ]
  }
 ],
 "10216": [
  {
   "bundle": "c769bc5fc26ac5f45de8521a3bd998d2a86705612e1408d92a5b05164e93cbb0",
   "name": "10216_Faust_YunaAppearance",
   "pair": [
    "302b370f7163ba12f0255b8463a8b78c",
    "019fc06f3dc7f894d1525a91845aab20"
   ],
   "voice": [
    [
     7,
     "battle_s1_10216_1_1"
    ],
    [
     7,
     "battle_s1_10216_1_2"
    ],
    [
     8,
     "battle_s1_10216_1_1-02"
    ],
    [
     8,
     "battle_s1_10216_1_2-02"
    ],
    [
     9,
     "battle_s1_10216_1_2-05"
    ],
    [
     9,
     "battle_s2_10216_1_1-03"
    ],
    [
     9,
     "battle_s2_10216_1_2"
    ],
    [
     9,
     "battle_s3_10216_1_3-03"
    ],
    [
     10,
     "battle_s1_10216_1_2-03"
    ],
    [
     10,
     "battle_s2_10216_1_1-01"
    ],
    [
     11,
     "battle_special_10216_5"
    ],
    [
     12,
     "battle_special_10216_6"
    ],
    [
     13,
     "battle_s2_10216_1_2-01"
    ],
    [
     13,
     "battle_s2_10216_1_2-04"
    ],
    [
     17,
     "battle_s1_10216_1_2"
    ],
    [
     17,
     "battle_s1_10216_1_2-02"
    ],
    [
     17,
     "battle_s1_10216_1_2-03"
    ],
    [
     37,
     "battle_s3_10216_1_2-01"
    ],
    [
     37,
     "battle_s3_10216_1_2-03"
    ]
   ]
  }
 ],
 "10301": [
  {
   "bundle": "e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44",
   "name": "10301_Donquixote_BaseAppearance",
   "pair": [
    "54891ccf4678b161cb37405778ef37d2",
    "0d01e98fbca3eab248a0f82ca1caf0c6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10301_1"
    ],
    [
     9,
     "battle_s3_10301_1_1"
    ],
    [
     9,
     "battle_s3_10301_1_3"
    ]
   ]
  }
 ],
 "10302": [
  {
   "bundle": "e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44",
   "name": "10302_Donquixote_WAppearance",
   "pair": [
    "54891ccf4678b161cb37405778ef37d2",
    "0d01e98fbca3eab248a0f82ca1caf0c6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10302_1_1"
    ],
    [
     8,
     "battle_s2_10302_1_2"
    ],
    [
     8,
     "battle_s2_10302_1_3"
    ],
    [
     9,
     "battle_s3_10302_1_1"
    ],
    [
     9,
     "battle_s3_10302_1_2"
    ],
    [
     9,
     "battle_s3_10302_1_3"
    ],
    [
     9,
     "battle_s3_10302_1_4"
    ]
   ]
  }
 ],
 "10303": [
  {
   "bundle": "e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44",
   "name": "10303_Donquixote_ShiAssoAppearance",
   "pair": [
    "54891ccf4678b161cb37405778ef37d2",
    "0d01e98fbca3eab248a0f82ca1caf0c6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10303_1"
    ],
    [
     9,
     "battle_s3_10303_1"
    ]
   ]
  }
 ],
 "10304": [
  {
   "bundle": "e286585366aec7de2956623f2fcf96b3d3cd82ae2f1da02e99eba21f4f707c44",
   "name": "10304_Donquixote_NCorpAppearance",
   "pair": [
    "54891ccf4678b161cb37405778ef37d2",
    "0d01e98fbca3eab248a0f82ca1caf0c6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10304_1_1"
    ],
    [
     8,
     "battle_s2_10304_1_2"
    ],
    [
     9,
     "battle_s3_10304_1_1"
    ],
    [
     9,
     "battle_s3_10304_1_2"
    ]
   ]
  }
 ],
 "10305": [
  {
   "bundle": "69baa694c2a4445131661fed2aa6f725896034ad3bab03c04e88328d4064094f",
   "name": "10305_Donquixote_CinqAppearance",
   "pair": [
    "327af15329afb2ca81b6de96e8c0db91",
    "f655eafa0519deff17ee83154962a8fa"
   ],
   "voice": [
    [
     7,
     "battle_s3_10305_1_1-01"
    ],
    [
     7,
     "battle_s3_10305_1_2-01"
    ],
    [
     8,
     "battle_s3_10305_1_1-03"
    ],
    [
     8,
     "battle_s3_10305_1_2-02"
    ],
    [
     9,
     "battle_s2_10305_1_1"
    ],
    [
     9,
     "battle_s3_10305_1_2"
    ],
    [
     9,
     "battle_s3_10305_1_3"
    ]
   ]
  }
 ],
 "10306": [
  {
   "bundle": "42e744459ccb8ccc6527cca171d07342d8fae4c4f23b91096cfbe88c9a9d0ec9",
   "name": "10306_Donquixote_MiddleFingerAppearance",
   "pair": [
    "cf961c90a478b28d385caa3aa3088748",
    "f03ee158701c7ca8726c98762493e4be"
   ],
   "voice": [
    [
     7,
     "battle_s2_10306_1_1"
    ],
    [
     8,
     "battle_s2_10306_1_1-01"
    ],
    [
     9,
     "battle_s2_10306_1_1-02"
    ],
    [
     9,
     "battle_s3_10306_1_1"
    ],
    [
     10,
     "battle_s2_10306_1_1"
    ],
    [
     17,
     "battle_s2_10305_1_1-01"
    ]
   ]
  }
 ],
 "10307": [
  {
   "bundle": "00b5074b01c9058dc2fca16211ee276b5f0de37de307542b02e071c9df743836",
   "name": "10307_Donquixote_MeatLanternAppearance",
   "pair": [
    "32d1ff2b902d8e462d6874a2b47f92cd",
    "232b2bbd295dcd8da1b695161972071a"
   ],
   "voice": [
    [
     7,
     "battle_s2_10307_1-01"
    ],
    [
     8,
     "battle_s2_10307_1-02"
    ],
    [
     8,
     "battle_s2_10307_1-05"
    ],
    [
     8,
     "battle_s2_10307_1-06"
    ],
    [
     17,
     "battle_s2_10307_1-04"
    ]
   ]
  }
 ],
 "10308": [
  {
   "bundle": "32d3d1aad9a001f5b811b7f90299665be0fb0547c6ec9dc1cbb84839e730f561",
   "name": "10308_Donquixote_SwordGroupAppearance",
   "pair": [
    "5d161a4e453dcbab96aa01d64d5552b6",
    "0c94ef8fe9f21ff5939a26b5da459345"
   ],
   "voice": [
    [
     7,
     "battle_s2_10308_1_1-02"
    ],
    [
     7,
     "battle_s2_10308_1_2-02"
    ],
    [
     8,
     "battle_s2_10308_1_1-05"
    ],
    [
     8,
     "battle_s2_10308_1_2-04"
    ],
    [
     9,
     "battle_s2_10308_1_2-05"
    ],
    [
     9,
     "battle_s3_10308_1_1-04"
    ],
    [
     9,
     "battle_s3_10308_1_3-03"
    ],
    [
     17,
     "battle_s2_10308_1_1-01"
    ],
    [
     17,
     "battle_s3_10308_1_1-02"
    ]
   ]
  }
 ],
 "10309": [
  {
   "bundle": "881c2e385fa2eba52ec1c3f8c2aba525cd1615eac9e06bd91ad9f16929deeb28",
   "name": "10309_Donquixote_TCorpAppearance",
   "pair": [
    "d24625f3007c6b85f02025030d244418",
    "84a2dd2f4ad046c5ae44f4b02f15b4bb"
   ],
   "voice": [
    [
     7,
     "battle_s2_10309_1_4"
    ],
    [
     7,
     "battle_s2_10309_1_4-01"
    ],
    [
     8,
     "battle_s2_10309_1_2-02"
    ],
    [
     8,
     "battle_s2_10309_1_3"
    ],
    [
     8,
     "battle_s3_10309_1_2-01"
    ],
    [
     9,
     "battle_s2_10309_1_1"
    ],
    [
     9,
     "battle_s2_10309_1_2-02"
    ],
    [
     9,
     "battle_s3_10309_1_3-01"
    ],
    [
     9,
     "battle_s3_10309_1_3-02"
    ],
    [
     9,
     "battle_s3_10309_1_3-03"
    ],
    [
     17,
     "battle_s2_10309_1_4"
    ],
    [
     17,
     "battle_s3_10309_1_2"
    ],
    [
     17,
     "battle_s3_10309_1_3"
    ]
   ]
  }
 ],
 "10310": [
  {
   "bundle": "9b80c5b171e447f0e1d45a72dad5842588f6ddca5fe1c89562d18bddc4ceed24",
   "name": "10310_Donquixote_DarkSanchoAppearance",
   "pair": [
    "7494309db717b4c1dfe619dd2c5d7404",
    "16b7c4ad53b2d4745f58a11829fa66d1"
   ],
   "voice": [
    [
     7,
     "battle_s2_10310_1_1"
    ],
    [
     7,
     "battle_s3_10310_1_2"
    ],
    [
     8,
     "battle_s2_10310_1_3"
    ],
    [
     8,
     "battle_s3_10310_1_2-01"
    ],
    [
     8,
     "battle_s3_10310_1_4"
    ],
    [
     9,
     "battle_react_10310_4-5-02"
    ],
    [
     9,
     "battle_s2_10310_1_2-01"
    ],
    [
     9,
     "battle_s3_10310_1_1-01"
    ],
    [
     9,
     "battle_s3_10310_1_3-01"
    ],
    [
     10,
     "battle_react_10310_4-6-02"
    ],
    [
     10,
     "battle_s2_10310_1_1-01"
    ],
    [
     11,
     "battle_react_10310_3-4"
    ],
    [
     11,
     "battle_react_10310_3-4-1"
    ],
    [
     12,
     "battle_react_10310_4-4"
    ],
    [
     12,
     "battle_react_10310_4-4-1"
    ],
    [
     13,
     "battle_react_10310_6-4"
    ],
    [
     13,
     "battle_react_10310_6-4-1"
    ],
    [
     14,
     "battle_react_10310_4-5-01"
    ],
    [
     14,
     "battle_react_10310_5-2"
    ],
    [
     14,
     "battle_react_10310_5-2-1"
    ],
    [
     14,
     "battle_s2_10310_1_2-01"
    ],
    [
     14,
     "battle_s3_10310_1_4-01"
    ],
    [
     17,
     "battle_react_10310_3-5"
    ],
    [
     17,
     "battle_react_10310_3-6-02"
    ],
    [
     17,
     "battle_react_10310_4-5-01"
    ],
    [
     20,
     "battle_react_10310_3-5"
    ],
    [
     20,
     "battle_react_10310_3-5-02"
    ],
    [
     21,
     "battle_react_10310_3-6-02"
    ],
    [
     21,
     "battle_react_10310_4-6-02"
    ],
    [
     22,
     "battle_react_10310_6-5-03"
    ],
    [
     22,
     "battle_react_10310_6-5-04"
    ],
    [
     37,
     "battle_react_10310_3-5-01"
    ],
    [
     37,
     "battle_react_10310_3-6-02"
    ],
    [
     37,
     "battle_react_10310_4-5"
    ],
    [
     37,
     "battle_react_10310_4-5-02"
    ],
    [
     37,
     "battle_react_10310_6-5-01"
    ],
    [
     37,
     "battle_react_10310_6-5-04"
    ],
    [
     37,
     "battle_s3_10310_1_1"
    ]
   ]
  }
 ],
 "10311": [
  {
   "bundle": "764823b260888b415a5a82577686cb061ddbebf2562c321ff729dc990994a2b7",
   "name": "10311_Donquixote_Cinq_EastAppearance",
   "pair": [
    "9cb1eb0b0ad447c72168185624e05936",
    "862dd214713e5779e7c6198e2f089939"
   ],
   "voice": [
    [
     7,
     "battle_s2_10311_1_1-01"
    ],
    [
     7,
     "battle_s2_10311_1_2-04"
    ],
    [
     8,
     "battle_s3_10311_1_1-02"
    ],
    [
     8,
     "battle_s3_10311_1_2-01"
    ],
    [
     8,
     "battle_s3_10311_1_2-02"
    ],
    [
     9,
     "battle_s3_10311_1_1-03"
    ],
    [
     9,
     "battle_s3_10311_1_1-04"
    ],
    [
     9,
     "battle_s3_10311_1_2-04"
    ],
    [
     9,
     "battle_s3_10311_1_3"
    ],
    [
     17,
     "battle_s2_10311_1_1-02"
    ],
    [
     17,
     "battle_s2_10311_1_1-03"
    ],
    [
     17,
     "battle_s3_10311_1_2-03"
    ]
   ]
  }
 ],
 "10312": [
  {
   "bundle": "d3db6a20efca96ea3d2e6836f1d352da59a160008fb50607ada2b920f3fe3078",
   "name": "10312_Donquixote_HatredAppearance",
   "pair": [
    "e6b081766c20bd8f57b6c07e172c0e5c",
    "0cc958d17d6e9898ae11bf32ff497624"
   ],
   "voice": [
    [
     7,
     "battle_s2_10312_1_1"
    ],
    [
     7,
     "battle_s2_10312_1_1-06"
    ],
    [
     8,
     "battle_s2_10312_1_1-03"
    ],
    [
     8,
     "battle_s2_10312_1_2-02"
    ],
    [
     8,
     "battle_s2_10312_1_3"
    ],
    [
     9,
     "battle_s3_10312_1_1-01"
    ],
    [
     9,
     "battle_s3_10312_1_2-03"
    ],
    [
     9,
     "battle_s3_hysteric_10312_1_1"
    ],
    [
     9,
     "battle_s3_hysteric_10312_1_4"
    ],
    [
     10,
     "battle_s3_10312_1_1-04"
    ],
    [
     10,
     "battle_s3_10312_1_3"
    ],
    [
     10,
     "battle_s3_hysteric_10312_1_2-02"
    ],
    [
     17,
     "battle_s2_hysteric_10312_1_1"
    ],
    [
     17,
     "battle_s2_hysteric_10312_1_1-01"
    ],
    [
     17,
     "battle_s2_hysteric_10312_1_1-02"
    ],
    [
     37,
     "battle_s2_hysteric_10312_1_1-01"
    ],
    [
     37,
     "battle_s2_hysteric_10312_1_1-04"
    ],
    [
     37,
     "battle_s2_hysteric_10312_1_1-05"
    ]
   ]
  }
 ],
 "10313": [
  {
   "bundle": "f04ae21a488d35d18eb615e4d7bfdf50531611bc700d9dc0b1f35042724df6ef",
   "name": "10313_Donquixote_Heishou_WeiAppearance",
   "pair": [
    "d035e627e04d20402e13193656590e07",
    "47d7a1dde5582e2f5df294829a2b29b8"
   ],
   "voice": [
    [
     7,
     "battle_s2_10313_1_1-02"
    ],
    [
     7,
     "battle_s2_10313_1_1-03"
    ],
    [
     8,
     "battle_s2_10313_1_1"
    ],
    [
     8,
     "battle_s2_10313_1_2-03"
    ],
    [
     8,
     "battle_s2_10313_1_3"
    ],
    [
     8,
     "battle_s2_10313_1_3-01"
    ],
    [
     9,
     "battle_s2_10313_1_1-04"
    ],
    [
     9,
     "battle_s2_10313_1_2-04"
    ],
    [
     9,
     "battle_s3_10313_1_2"
    ],
    [
     9,
     "battle_s3_10313_1_4"
    ],
    [
     10,
     "battle_s2_10313_1_1-05"
    ],
    [
     10,
     "battle_s2_10313_1_2-05"
    ],
    [
     17,
     "battle_s2_10313_1_1-01"
    ],
    [
     17,
     "battle_s2_10313_1_2"
    ],
    [
     17,
     "battle_s2_10313_1_2-05"
    ],
    [
     37,
     "battle_s2_10313_1_3-02"
    ],
    [
     37,
     "battle_s3_10313_1_3"
    ]
   ]
  }
 ],
 "10314": [
  {
   "bundle": "faee33e4a3e60f171401d2f62bdce4d9c26a3c7af6d4789f24ef60688812ab16",
   "name": "10314_Donquixote_Index_DiscipleAppearance",
   "pair": [
    "4c3cc603588063c796d9dc13b598511d",
    "6e30b1eb614737919ac415e11f4c4861"
   ],
   "voice": [
    [
     7,
     "battle_s2_10314_1_1"
    ],
    [
     8,
     "battle_s2_10314_1_1-02"
    ],
    [
     8,
     "battle_s2_10314_1_2-01"
    ],
    [
     8,
     "battle_s2_10314_1_2-03"
    ],
    [
     9,
     "battle_special_10314_2"
    ],
    [
     9,
     "battle_special_10314_2-01"
    ],
    [
     10,
     "battle_s2_10314_1_1"
    ],
    [
     10,
     "battle_s2_10314_1_2"
    ],
    [
     17,
     "battle_s2_10314_1_1-02"
    ],
    [
     17,
     "battle_s3_10314_1_1"
    ],
    [
     17,
     "battle_s3_10314_1_1-01"
    ],
    [
     37,
     "battle_s2_10314_1_1-01"
    ]
   ]
  },
  {
   "bundle": "faee33e4a3e60f171401d2f62bdce4d9c26a3c7af6d4789f24ef60688812ab16",
   "name": "10314_Donquixote_Index_Disciple_AwakenAppearance",
   "pair": [
    "4c3cc603588063c796d9dc13b598511d",
    "6e30b1eb614737919ac415e11f4c4861"
   ],
   "voice": [
    [
     7,
     "battle_s3_10314_1_1-01"
    ],
    [
     7,
     "battle_s3_10314_1_2"
    ],
    [
     8,
     "battle_s3_10314_1_2-03"
    ],
    [
     8,
     "battle_s3_10314_1_3-03"
    ],
    [
     9,
     "battle_s3_10314_1_1-01"
    ],
    [
     9,
     "battle_s3_10314_1_2-01"
    ],
    [
     9,
     "battle_s3_10314_1_3"
    ],
    [
     9,
     "battle_s3_10314_1_4"
    ],
    [
     9,
     "battle_s3_10314_1_4-01"
    ],
    [
     10,
     "battle_s3_10314_1_1-02"
    ],
    [
     10,
     "battle_s3_10314_1_4-02"
    ],
    [
     17,
     "battle_s3_10314_1_1-02"
    ],
    [
     17,
     "battle_s3_10314_1_3-01"
    ],
    [
     17,
     "battle_s3_10314_1_3-02"
    ],
    [
     37,
     "battle_s3_10314_1_2-02"
    ]
   ]
  }
 ],
 "10315": [
  {
   "bundle": "34041e8eaa97a739c8807da81c44a47dbb2a1d451892e742af9f4280450ad871",
   "name": "10315_Donquixote_LeNoir_CaptainAppearance",
   "pair": [
    "a5ea16604ab6baf0071278f2ed5adbfd",
    "5525911015a6c418be213c6f5842311b"
   ],
   "voice": [
    [
     7,
     "battle_s1_10315_1_1"
    ],
    [
     7,
     "battle_s1_10315_1_2"
    ],
    [
     8,
     "battle_s1_10315_1_1-03"
    ],
    [
     8,
     "battle_s2_10315_1_3"
    ],
    [
     9,
     "battle_s3_10315_1_1"
    ],
    [
     9,
     "battle_s3_10315_1_2"
    ],
    [
     9,
     "battle_s3_10315_1_3"
    ],
    [
     10,
     "battle_s1_10315_1_1-01"
    ],
    [
     10,
     "battle_s1_10315_1_1-03"
    ],
    [
     10,
     "battle_s1_10315_1_2"
    ],
    [
     12,
     "battle_special_10315_2_1"
    ],
    [
     12,
     "battle_special_10315_2_2-01"
    ],
    [
     12,
     "battle_special_10315_2_2-02"
    ],
    [
     13,
     "battle_special_10315_4"
    ],
    [
     17,
     "battle_s1_10315_1_1-01"
    ],
    [
     17,
     "battle_s1_10315_1_1-02"
    ],
    [
     17,
     "battle_s2_10315_1_1-01"
    ],
    [
     37,
     "battle_s3_10315_1_2"
    ]
   ]
  }
 ],
 "10316": [
  {
   "bundle": "2a515efdfc17644700f96a09bae1f805b76dd842b71aec850bf39734fa5c06cf",
   "name": "10316_Donquixote_WedgeAppearance",
   "pair": [
    "ac41703fafe9f5910caf6b062f2c5234",
    "68615822ca45068b205fd77ee6a0124c"
   ],
   "voice": [
    [
     7,
     "battle_s2_10316_1_2"
    ],
    [
     8,
     "battle_s2_10316_1_1"
    ],
    [
     8,
     "battle_special_10316_4_5-01"
    ],
    [
     9,
     "battle_s2_10316_1_1-01"
    ],
    [
     9,
     "battle_s2_10316_1_3-01"
    ],
    [
     9,
     "battle_s3_10316_1"
    ],
    [
     9,
     "battle_special_10316_4_1"
    ],
    [
     10,
     "battle_special_10316_2_3"
    ],
    [
     10,
     "battle_special_11017_2"
    ],
    [
     11,
     "battle_s2_10316_1_1-01"
    ],
    [
     11,
     "battle_s2_11017_1_1-01"
    ],
    [
     11,
     "battle_special_10316_4_1"
    ],
    [
     11,
     "battle_special_10316_4_1-01"
    ],
    [
     11,
     "battle_special_10316_4_2-01"
    ],
    [
     11,
     "battle_special_10316_4_5"
    ],
    [
     11,
     "battle_special_10316_4_6"
    ],
    [
     11,
     "battle_special_11017_3_1"
    ],
    [
     11,
     "battle_special_11017_3_1-01"
    ],
    [
     11,
     "battle_special_11017_3_2-01"
    ],
    [
     11,
     "battle_special_11017_3_4"
    ],
    [
     11,
     "battle_special_11017_4"
    ],
    [
     12,
     "battle_special_10316_6_3"
    ],
    [
     12,
     "battle_special_10316_6_4"
    ],
    [
     12,
     "battle_special_11017_5_8"
    ],
    [
     12,
     "battle_special_11017_6"
    ],
    [
     13,
     "battle_special_10316_6_3"
    ],
    [
     13,
     "battle_special_10316_6_4"
    ],
    [
     17,
     "battle_s2_10316_1_2-01"
    ],
    [
     17,
     "battle_special_10316_4_1-01"
    ],
    [
     17,
     "battle_special_10316_6_1-01"
    ],
    [
     37,
     "battle_special_10316_6_2-01"
    ],
    [
     37,
     "battle_special_11017_5_4"
    ]
   ]
  }
 ],
 "10401": [
  {
   "bundle": "6feae94dae6ce219159b1515011331ddbc4f74cfba042b84c272bcf7b78e8489",
   "name": "10401_Ryoshu_BaseAppearance",
   "pair": [
    "0ec8bbd75313d47e5cad8f4232ce2efc",
    "7d33dd4aa80eafed760813acd19f4cd6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10401_1_1"
    ],
    [
     8,
     "battle_s2_10401_1_2"
    ],
    [
     9,
     "battle_s3_10401_1_1"
    ],
    [
     9,
     "battle_s3_10401_1_2"
    ]
   ]
  },
  {
   "bundle": "9ed9d54c3e0b833558d612124aa89d108f772524574d8cdd66ca5a25c280ecb6",
   "name": "10401_Ryoshu_Base_CP9Appearance",
   "pair": [
    "74dd62aa5c1ac9d322a5e10f760aad7b",
    "9a2802ab58a73a468c89b9a1fb6e198c"
   ],
   "voice": [
    [
     8,
     "battle_s2_10401_1_1"
    ],
    [
     8,
     "battle_s2_10401_1_2"
    ],
    [
     9,
     "battle_s3_10401_1_1"
    ],
    [
     9,
     "battle_s3_10401_1_2"
    ]
   ]
  }
 ],
 "10402": [
  {
   "bundle": "6feae94dae6ce219159b1515011331ddbc4f74cfba042b84c272bcf7b78e8489",
   "name": "10402_Ryoshu_SevenAssoAppearance",
   "pair": [
    "0ec8bbd75313d47e5cad8f4232ce2efc",
    "7d33dd4aa80eafed760813acd19f4cd6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10402_1"
    ],
    [
     9,
     "battle_s2_10402_1"
    ],
    [
     9,
     "battle_s3_10402_1"
    ]
   ]
  }
 ],
 "10403": [
  {
   "bundle": "6feae94dae6ce219159b1515011331ddbc4f74cfba042b84c272bcf7b78e8489",
   "name": "10403_Ryoshu_BlackCloudAppearance",
   "pair": [
    "0ec8bbd75313d47e5cad8f4232ce2efc",
    "7d33dd4aa80eafed760813acd19f4cd6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10403_1_1"
    ],
    [
     8,
     "battle_s2_10403_1_2"
    ],
    [
     9,
     "battle_s3_10403_1_1"
    ],
    [
     9,
     "battle_s3_10403_1_2"
    ]
   ]
  }
 ],
 "10404": [
  {
   "bundle": "6feae94dae6ce219159b1515011331ddbc4f74cfba042b84c272bcf7b78e8489",
   "name": "10404_Ryoshu_PierreAppearance",
   "pair": [
    "0ec8bbd75313d47e5cad8f4232ce2efc",
    "7d33dd4aa80eafed760813acd19f4cd6"
   ],
   "voice": [
    [
     8,
     "battle_s2_10404_1"
    ],
    [
     8,
     "battle_s2_10404_1_v"
    ],
    [
     9,
     "battle_s3_10404_1_1"
    ],
    [
     9,
     "battle_s3_10404_1_2"
    ],
    [
     9,
     "battle_s3_10404_1_3"
    ],
    [
     9,
     "battle_s3_10404_1_4"
    ]
   ]
  }
 ],
 "10405": [
  {
   "bundle": "5687d0b4bedc9634f50e46cb83fb841718eada733a9d15345bab2d106128acad",
   "name": "10405_Ryoshu_WCorpAppearance",
   "pair": [
    "e875a2a712a614646052a1c0c742620c",
    "784585efca91070c5880d11605d86d31"
   ],
   "voice": [
    [
     7,
     "battle_s_1_10405-16"
    ],
    [
     7,
     "battle_s_1_10405-18"
    ],
    [
     8,
     "battle_s_1_10405-08"
    ],
    [
     8,
     "battle_s_1_10405-15"
    ],
    [
     9,
     "battle_s_1_10405"
    ],
    [
     9,
     "battle_s_1_10405-02"
    ]
   ]
  }
 ],
 "10406": [
  {
   "bundle": "9ff4920e30ba1ab069fbde93efb1f82dd4d7e08569825a93001506c6f58d47b8",
   "name": "10406_Ryoshu_LCCBAppearance",
   "pair": [
    "e806b2520fb133702791ff4ce7436c94",
    "428c542498178fdc55c5cb70e2c4f4d8"
   ],
   "voice": [
    [
     7,
     "battle_s0_10406_13"
    ],
    [
     8,
     "battle_s0_10406_04"
    ],
    [
     8,
     "battle_s0_10406_19"
    ],
    [
     9,
     "battle_s0_10406_03"
    ],
    [
     9,
     "battle_s0_10406_10"
    ],
    [
     9,
     "battle_s0_10406_20"
    ]
   ]
  }
 ],
 "10407": [
  {
   "bundle": "1daa310709b584a91bf74eb07cb8e88452cc592f6bd2d9a90987c4eabfb58301",
   "name": "10407_Ryoshu_LiuAppearance",
   "pair": [
    "1c7f73a247fb7c77f7e3e85b27bd53c8",
    "5bc4f69edbff34749f01fc04fdf84f9a"
   ],
   "voice": [
    [
     7,
     "battle_s2_10407_1_1"
    ],
    [
     7,
     "battle_s2_10407_1_1-01"
    ],
    [
     8,
     "battle_s3_10407_1_1_1-02"
    ],
    [
     8,
     "battle_s3_10407_1_1_2-01"
    ],
    [
     9,
     "battle_s3_10407_1_1_1-01"
    ],
    [
     9,
     "battle_s3_10407_1_1_2"
    ],
    [
     9,
     "battle_s3_10407_1_1_3"
    ],
    [
     9,
     "battle_s3_10407_1_1_3-02"
    ],
    [
     17,
     "battle_s2_10407_1_1-02"
    ]
   ]
  }
 ],
 "10408": [
  {
   "bundle": "732a045e5538351968525dfd743f1a75eb769177344ac6ed5289c9aaf6e42985",
   "name": "10408_Ryoshu_NellyAppearance",
   "pair": [
    "be479aa6254a64dbc78e02a89ea4bc81",
    "c5b949d0af9a85f28c541253c4032708"
   ],
   "voice": [
    [
     7,
     "battle_s2_10408_1_1_1"
    ],
    [
     7,
     "battle_s2_10408_1_1_1-02"
    ],
    [
     8,
     "battle_s2_10408_1_1_2-02"
    ],
    [
     8,
     "battle_s3_10408_1_1_2"
    ],
    [
     8,
     "battle_s3_10408_1_1_3-01"
    ],
    [
     9,
     "battle_s3_10407_1_1_3-01"
    ],
    [
     9,
     "battle_s3_10408_1_1_3"
    ],
    [
     9,
     "battle_s3_10408_1_1_4"
    ],
    [
     17,
     "battle_s2_10408_1_1_2-01"
    ]
   ]
  }
 ],
 "10409": [
  {
   "bundle": "1d7e15fc90c6994cae1291ad134ad1c8f487c8815ef8e2c82c86a0ad304c3bb9",
   "name": "10409_Ryoshu_YuroAppearance",
   "pair": [
    "8ebc70fb56570da5e3195df8ac24cf0b",
    "0f878e09d8f95e0ed4438cfa7deca5ea"
   ],
   "voice": [
    [
     7,
     "battle_s3_10409_1_1_2-01"
    ],
    [
     7,
     "battle_s3_10409_1_1_2-02"
    ],
    [
     8,
     "battle_s2_10409_1_1_2-01"
    ],
    [
     8,
     "battle_s2_10409_1_1_3"
    ],
    [
     8,
     "battle_s2_10409_1_1_3-01"
    ],
    [
     9,
     "battle_s3_10409_1_1_1"
    ],
    [
     9,
     "battle_s3_10409_1_1_2-02"
    ],
    [
     9,
     "battle_s3_10409_1_1_3"
    ],
    [
     9,
     "battle_s3_10409_1_1_4-02"
    ],
    [
     17,
     "battle_s3_10409_1_1_2-01"
    ]
   ]
  }
 ],
 "10410": [
  {
   "bundle": "bae989d244234009fa533b925d9cefb24574e2520775dfd3722244d2a6ea8345",
   "name": "10410_Ryoshu_SpiderBudAppearance",
   "pair": [
    "1a6e5d63c294e65e3dbd56fced208030",
    "ec8bb73ae5c9ca6587e07b8910ef799f"
   ],
   "voice": [
    [
     7,
     "battle_s2_10410_1_1"
    ],
    [
     7,
     "battle_s2_10410_1_2"
    ],
    [
     8,
     "battle_s2_10410_1_1-01"
    ],
    [
     8,
     "battle_s2_10410_1_1-02"
    ],
    [
     8,
     "battle_s2_10410_1_2-01"
    ],
    [
     8,
     "battle_s3_10410_1_2"
    ],
    [
     9,
     "battle_s2_10410_1_2"
    ],
    [
     9,
     "battle_s3_10410_1_1-01"
    ],
    [
     9,
     "battle_s3_10410_1_2-01"
    ],
    [
     9,
     "battle_s3_10410_1_txt"
    ],
    [
     10,
     "battle_s2_10410_1_2-01"
    ],
    [
     10,
     "battle_s3_10410_1_txt-01"
    ],
    [
     11,
     "battle_s2_10410_1_2-02"
    ],
    [
     11,
     "battle_s3_10410_1_1-01"
    ]
   ]
  }
 ],
 "10411": [
  {
   "bundle": "9c85879996095c64c590bea51811f629e3de79c4649c32f44f1ab26778fdaddb",
   "name": "10411_Ryoshu_BlackHand_MaoAppearance",
   "pair": [
    "b4a2aa566a790dfa6d340896dbf8eefb",
    "afb5419f8bc80a94ff98e7df8a50a08f"
   ],
   "voice": [
    [
     7,
     "battle_s2_10411_1_0-01"
    ],
    [
     7,
     "battle_s2_10411_1_1"
    ],
    [
     7,
     "battle_s2_10411_1_2-0"
    ],
    [
     8,
     "battle_s2_10411_1_2"
    ],
    [
     8,
     "battle_s3_10411_1_2-02"
    ],
    [
     9,
     "battle_s2_10411_1_2-03"
    ],
    [
     9,
     "battle_s3_10411_1_2-01"
    ],
    [
     9,
     "battle_s3_10411_1_2-02"
    ],
    [
     9,
     "battle_s3_10411_1_4-04"
    ],
    [
     17,
     "battle_s2_10411_1_2-0-03"
    ],
    [
     17,
     "battle_s3_10411_1_1"
    ],
    [
     17,
     "battle_s3_10411_1_3-01"
    ]
   ]
  }
 ],
 "10412": [
  {
   "bundle": "167976db083f0bbf20e14a6feafa93d64b7b8c805057ea8f05ac1c7f29a97179",
   "name": "10412_Ryoshu_JiahuanAppearance",
   "pair": [
    "28f113ae850edd17f897f01f328297c0",
    "68a3b33f35f1d62eccc02c1323677447"
   ],
   "voice": [
    [
     7,
     "battle_s2_10412_1_1-02"
    ],
    [
     7,
     "battle_s2_10412_1_1-03"
    ],
    [
     8,
     "battle_s2_10412_1_1-01"
    ],
    [
     8,
     "battle_s3_10412_1_3-01"
    ],
    [
     9,
     "battle_s2_10412_1_1-04"
    ],
    [
     9,
     "battle_s2_10412_1_3-02"
    ],
    [
     9,
     "battle_special_10412_4_A"
    ],
    [
     10,
     "battle_s3_10412_1_1"
    ],
    [
     10,
     "battle_s3_10412_1_4"
    ],
    [
     17,
     "battle_s2_10412_1_2-01"
    ],
    [
     17,
     "battle_s2_10412_1_2-04"
    ],
    [
     37,
     "battle_s2_10412_1_2-02"
    ],
    [
     37,
     "battle_s2_10412_1_3-03"
    ]
   ]
  }
 ],
 "10413": [
  {
   "bundle": "98448b94635c5a69710ab42ea8dd705e8b6f59f46b3535e12bab845e14cad98b",
   "name": "10413_Ryoshu_LindaiyuAppearance",
   "pair": [
    "434cfafc5b1cc84f6c9ef2978c7a8e96",
    "bb1e461a866f1ed51a018c6a9e6598d4"
   ],
   "voice": [
    [
     7,
     "battle_s2_10413_1_1-01"
    ],
    [
     7,
     "battle_s2_10413_1_2-01"
    ],
    [
     8,
     "battle_s2_10413_1_1-02"
    ],
    [
     8,
     "battle_s2_10413_1_2"
    ],
    [
     8,
     "battle_s2_10413_1_2-02"
    ],
    [
     9,
     "battle_s2_10413_1_1-02"
    ],
    [
     9,
     "battle_s3_10413_1_2-02"
    ],
    [
     9,
     "battle_s3_10413_1_3-02"
    ],
    [
     9,
     "battle_s3_10413_1_4-01"
    ],
    [
     9,
     "battle_s3_10413_1_4-02"
    ],
    [
     17,
     "battle_s2_10413_1_1-03"
    ],
    [
     17,
     "battle_s3_10413_1_1-01"
    ],
    [
     17,
     "battle_s3_10413_1_2-01"
    ],
    [
     37,
     "battle_s2_10413_1_1-01"
    ],
    [
     37,
     "battle_s3_10413_1_1-02"
    ],
    [
     37,
     "battle_s3_10413_1_4"
    ],
    [
     37,
     "battle_s3_10413_1_4-03"
    ]
   ]
  }
 ],
 "10414": [
  {
   "bundle": "cf974ff4f9b7274f6f3d36afe8dc48d212147015307c341ee30642be9d296fd9",
   "name": "10414_Ryoshu_AriuneAppearance",
   "pair": [
    "dc8a18674de826362dcd02a6fa1c2b10",
    "732ddaea30ff8802c59c5f8f4fdad904"
   ],
   "voice": [
    [
     7,
     "battle_s2_10414_1_1-04"
    ],
    [
     8,
     "battle_s2_10414_1_1-01"
    ],
    [
     8,
     "battle_s2_10414_1_1-02"
    ],
    [
     8,
     "battle_s2_10414_1_1-03"
    ],
    [
     9,
     "battle_s2_10414_1_1-03"
    ],
    [
     9,
     "battle_s3_10414_1_2"
    ],
    [
     10,
     "battle_special_10414_1-3"
    ],
    [
     11,
     "battle_special_10414_4"
    ],
    [
     17,
     "battle_s2_10414_1_1-02"
    ],
    [
     17,
     "battle_s2_10414_1_1-03"
    ],
    [
     20,
     "battle_special_10414_3"
    ],
    [
     37,
     "battle_s2_10414_1_1-02"
    ],
    [
     37,
     "battle_s2_10414_1_1-03"
    ]
   ]
  }
 ],
 "10415": [
  {
   "bundle": "b0a507bc4ee4eff14759f493b52b1a58b607ea4f69f057770196b850ec921567",
   "name": "10415_Ryoshu_Pinky_FatherAppearance",
   "pair": [
    "8df1ab6948f49560fb5242170636ebc5",
    "1ec2b1065a2dd3beb9ef1748a21d7d39"
   ],
   "voice": [
    [
     7,
     "battle_s2_10415_1-06"
    ],
    [
     7,
     "battle_s2_10415_2-01"
    ],
    [
     8,
     "battle_s2_10415_2"
    ],
    [
     8,
     "battle_s2_10415_2-05"
    ],
    [
     9,
     "battle_s3_10415_1"
    ],
    [
     10,
     "battle_special_10415_8"
    ],
    [
     11,
     "battle_s2_10415_1"
    ],
    [
     11,
     "battle_s2_10415_1-01"
    ],
    [
     11,
     "battle_s2_10415_1-02"
    ],
    [
     11,
     "battle_s2_10415_1-05"
    ],
    [
     12,
     "battle_special_10415_11"
    ],
    [
     12,
     "battle_special_10415_9"
    ],
    [
     12,
     "battle_special_10415_9_1"
    ],
    [
     12,
     "battle_special_10415_9_2"
    ],
    [
     12,
     "battle_special_10415_9_3"
    ],
    [
     15,
     "battle_special_10415_10"
    ],
    [
     17,
     "battle_s3_10415_5"
    ],
    [
     17,
     "battle_s3_10415_7"
    ],
    [
     17,
     "battle_s3_10415_8"
    ],
    [
     24,
     "battle_s2_10415_2-02"
    ],
    [
     24,
     "battle_special_10415_1"
    ],
    [
     24,
     "battle_special_10415_1_2"
    ],
    [
     24,
     "battle_special_10415_4"
    ],
    [
     24,
     "battle_special_10415_5"
    ],
    [
     24,
     "battle_special_10415_6"
    ],
    [
     24,
     "battle_special_10415_7"
    ],
    [
     25,
     "battle_s3_10415_2"
    ],
    [
     25,
     "battle_s3_10415_5"
    ],
    [
     25,
     "battle_special_10415_11"
    ],
    [
     37,
     "battle_s2_10415_1-04"
    ],
    [
     37,
     "battle_s2_10415_2-03"
    ],
    [
     37,
     "battle_s3_10415_6"
    ]
   ]
  }
 ],
 "10416": [
  {
   "bundle": "879689fd1adfea61fffcabbe62054b7b05f92c2ae90263a6af1ac3738894772d",
   "name": "10416_Ryoshu_LeNoirAppearance",
   "pair": [
    "91cfc591c332f748c603c7f929bd9406",
    "cb6a003a631ba396901357a1b5b5d893"
   ],
   "voice": [
    [
     7,
     "battle_s2_10416_1_1"
    ],
    [
     7,
     "battle_s2_10416_1_2-02"
    ],
    [
     8,
     "battle_s2_10416_1_1-01"
    ],
    [
     8,
     "battle_s2_10416_1_2-01"
    ],
    [
     8,
     "battle_s2_10416_1_3"
    ],
    [
     9,
     "battle_s3_10416_1_1"
    ],
    [
     9,
     "battle_s3_10416_1_3"
    ],
    [
     9,
     "battle_s3_10416_1_4"
    ],
    [
     10,
     "battle_special_10416_1_1"
    ],
    [
     10,
     "battle_special_10416_1_2"
    ],
    [
     10,
     "battle_special_10416_1_3"
    ],
    [
     10,
     "battle_special_10416_1_4"
    ],
    [
     11,
     "battle_s1_10416_1_2"
    ],
    [
     11,
     "battle_special_10416_1_2"
    ],
    [
     17,
     "battle_s2_10416_1_1-03"
    ],
    [
     17,
     "battle_s2_10416_1_2"
    ],
    [
     17,
     "battle_s3_10416_1_2"
    ],
    [
     37,
     "battle_s2_10416_1_3-01"
    ]
   ]
  }
 ],
 "10501": [
  {
   "bundle": "cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d",
   "name": "10501_Meursault_BaseAppearance",
   "pair": [
    "bffb31050584a47fd9e65ca4363bf8eb",
    "1c4fc4380d424ef30983142869abddb3"
   ],
   "voice": [
    [
     8,
     "battle_s2_10501_1"
    ],
    [
     9,
     "battle_s3_10501_1_1"
    ],
    [
     9,
     "battle_s3_10501_1_2"
    ],
    [
     9,
     "battle_s3_10501_1_3"
    ],
    [
     9,
     "battle_s3_10501_1_4"
    ]
   ]
  }
 ],
 "10502": [
  {
   "bundle": "cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d",
   "name": "10502_Meursault_LiuAppearance",
   "pair": [
    "bffb31050584a47fd9e65ca4363bf8eb",
    "1c4fc4380d424ef30983142869abddb3"
   ],
   "voice": [
    [
     8,
     "battle_s2_10502_1_1"
    ],
    [
     8,
     "battle_s2_10502_1_2"
    ],
    [
     9,
     "battle_s3_10502_1_1"
    ],
    [
     9,
     "battle_s3_10502_1_2"
    ],
    [
     9,
     "battle_s3_10502_1_3"
    ]
   ]
  }
 ],
 "10503": [
  {
   "bundle": "cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d",
   "name": "10503_Meursault_WCorpAppearance",
   "pair": [
    "bffb31050584a47fd9e65ca4363bf8eb",
    "1c4fc4380d424ef30983142869abddb3"
   ],
   "voice": [
    [
     8,
     "battle_s2_10503_1_1"
    ],
    [
     8,
     "battle_s2_10503_1_2"
    ],
    [
     8,
     "battle_s2_10503_1_3"
    ],
    [
     9,
     "battle_s3_10503_1_1"
    ],
    [
     9,
     "battle_s3_10503_1_2"
    ],
    [
     9,
     "battle_s3_10503_1_3"
    ],
    [
     9,
     "battle_s3_10503_1_4"
    ]
   ]
  }
 ],
 "10504": [
  {
   "bundle": "cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d",
   "name": "10504_Meursault_NCorpGuidoAppearance",
   "pair": [
    "bffb31050584a47fd9e65ca4363bf8eb",
    "1c4fc4380d424ef30983142869abddb3"
   ],
   "voice": [
    [
     7,
     "battle_s2_10504_1_1"
    ],
    [
     8,
     "battle_s2_10504_1_1"
    ],
    [
     8,
     "battle_s2_10504_1_2"
    ],
    [
     9,
     "battle_s3_10504_1_1"
    ],
    [
     9,
     "battle_s3_10504_1_2"
    ]
   ]
  }
 ],
 "10505": [
  {
   "bundle": "ad9b40845b80783ba38c86bd812e1b6c5308da9e0a13128294f967ac9cb72164",
   "name": "10505_Meursault_HammerFixerAppearance",
   "pair": [
    "2e84a67ca44dcc9514109992dc7c708b",
    "7b909bd345e9039f94d2367b79ad06d3"
   ],
   "voice": [
    [
     8,
     "battle_s2_10505_1_1"
    ],
    [
     9,
     "battle_s3_10505_1_1"
    ],
    [
     9,
     "battle_s3_10505_1_2"
    ],
    [
     9,
     "battle_s3_10505_1_3"
    ]
   ]
  }
 ],
 "10506": [
  {
   "bundle": "19036abffb31c92fceea5dbba87758a7eb55855c11cbccb6a0d62c2b5cc09608",
   "name": "10506_Meursault_RCorpAppearance",
   "pair": [
    "3e91a8ac65e2da7a0ddd588f4e65e6a5",
    "7595626a64f76745a6ab0355426ef48b"
   ],
   "voice": [
    [
     8,
     "battle_s2_10506_1_1-01"
    ],
    [
     8,
     "battle_s2_10506_1_2-01"
    ],
    [
     9,
     "battle_s2_10506_1_2"
    ],
    [
     9,
     "battle_s3_10506_1_1"
    ]
   ]
  }
 ],
 "10507": [
  {
   "bundle": "f15ea6af1c4d615ca9aa7fe21f2b32e9ca2d4f850272853f2c8f77687e2e9fe4",
   "name": "10507_Meursault_MiddleFingerAppearance",
   "pair": [
    "1ef4bd4b82f2828226ce76619c36c99a",
    "47db392f302a772ee882cc6aa4c2e70f"
   ],
   "voice": [
    [
     7,
     "battle_s2_10507_1-05"
    ],
    [
     8,
     "battle_s2_10507_1-11"
    ],
    [
     9,
     "battle_s3_10507_1"
    ],
    [
     9,
     "battle_s3_10507_1-01"
    ],
    [
     17,
     "battle_s3_10507_1-16"
    ]
   ]
  }
 ],
 "10508": [
  {
   "bundle": "88a2676a55d532caa889c8407d02b6fe8cd75f0bda47975dbdda501378b028cf",
   "name": "10508_Meursault_KimSatGatAppearance",
   "pair": [
    "b22c5195f7f7b58f46c31166c0aa8459",
    "637783f68c26029e2d86d40087622a85"
   ],
   "voice": [
    [
     7,
     "battle_s2_10508_1_2-01"
    ],
    [
     7,
     "battle_s2_10508_1_3"
    ],
    [
     8,
     "battle_s2_10508_1_1-01"
    ],
    [
     8,
     "battle_s3_10508_1_3-03"
    ],
    [
     9,
     "battle_s3_10508_1_1-01"
    ],
    [
     10,
     "battle_s3_10508_1_1-02"
    ],
    [
     10,
     "battle_s3_10508_1_2-01"
    ],
    [
     10,
     "battle_s3_10508_1_3-02"
    ],
    [
     10,
     "battle_s3_10508_1_3-03"
    ],
    [
     10,
     "battle_s3_10508_1_4"
    ],
    [
     10,
     "battle_s3_10508_1_4-03"
    ],
    [
     10,
     "battle_s3_10508_1_5"
    ],
    [
     17,
     "battle_s2_10508_1_2"
    ],
    [
     17,
     "battle_s3_10508_1_2-02"
    ]
   ]
  }
 ],
 "10509": [
  {
   "bundle": "8083eafd69cf0de760f086c44acca0b49e70565903916aef3681ed842cefc879",
   "name": "10509_Meursault_DeadrabbitsAppearance",
   "pair": [
    "f3ef21ff977ddc734f574fbedc945806",
    "a2a464aea286293ec51380da53019faa"
   ],
   "voice": [
    [
     7,
     "battle_s2_10509_1_1_2-02"
    ],
    [
     8,
     "battle_s3_10509_1_1_1-05"
    ],
    [
     8,
     "battle_s3_10509_1_1_1-05-1"
    ],
    [
     9,
     "battle_s3_10509_1_1_1-03"
    ],
    [
     9,
     "battle_s3_10509_1_1_1-03-1"
    ],
    [
     9,
     "battle_s3_10509_1_1_1-04-1"
    ],
    [
     17,
     "battle_s2_10509_1_1_1-03"
    ]
   ]
  }
 ],
 "10510": [
  {
   "bundle": "aca3b98bfc123d3705cbf73f1b1b8f5e8d9c611759f8427d579d0a6c0d0d78f6",
   "name": "10510_Meursault_DieciAppearance",
   "pair": [
    "8565404b8975020d7d4b8f7711e6f2b9",
    "7b4bd16f45d216da7ad78bb01a46486d"
   ],
   "voice": [
    [
     7,
     "battle_s2_10510_1_5"
    ],
    [
     7,
     "battle_s2_10510_1_6"
    ],
    [
     8,
     "battle_s2_10510_1_13"
    ],
    [
     8,
     "battle_s2_10510_1_8"
    ],
    [
     8,
     "battle_s2_10510_1_9"
    ],
    [
     9,
     "battle_s2_10510_1_9"
    ],
    [
     9,
     "battle_s3_10510_1"
    ],
    [
     9,
     "battle_s3_10510_1-01"
    ],
    [
     17,
     "battle_s2_10510_1_5"
    ],
    [
     17,
     "battle_s2_10510_1_6"
    ]
   ]
  }
 ],
 "10511": [
  {
   "bundle": "1d2503a7c54b8f61082803ce810cb260e68d9ac254101f1adafda84d3166fcc7",
   "name": "10511_Meursault_CinqAppearance",
   "pair": [
    "b00edb09ccb3a6624495e8a629162d3e",
    "36de9d85d53bf563a08f15ba5816b067"
   ],
   "voice": [
    [
     7,
     "battle_s2_10511_1_1"
    ],
    [
     7,
     "battle_s2_10511_1_3-01"
    ],
    [
     8,
     "battle_s2_10511_1_2-02"
    ],
    [
     8,
     "battle_s2_10511_1_3-02"
    ],
    [
     9,
     "battle_s2_10511_1_1-01"
    ],
    [
     9,
     "battle_s3_10511_1_1"
    ],
    [
     9,
     "battle_s3_10511_1_2-02"
    ],
    [
     9,
     "battle_s3_10511_1_2-03"
    ],
    [
     17,
     "battle_s2_10511_1_1-02"
    ],
    [
     17,
     "battle_s2_10511_1_2"
    ],
    [
     17,
     "battle_s2_10511_1_3"
    ],
    [
     37,
     "battle_s3_10511_1_2"
    ]
   ]
  }
 ],
 "10512": [
  {
   "bundle": "ae6aaf8076c7aa6d498ca62615d6a2b430f2f410dca9eadc2408c40b0dd7971f",
   "name": "10512_Meursault_LeiHengAppearance",
   "pair": [
    "7c27469e3044a45077a55c54bf396212",
    "c6be430e9fc57b3d0904219cc00ff845"
   ],
   "voice": [
    [
     7,
     "battle_s2_10512_1_1-02"
    ],
    [
     7,
     "battle_s2_10512_1_2"
    ],
    [
     8,
     "battle_s2_10512_1_3-03"
    ],
    [
     8,
     "battle_s3_10512_1_1-04"
    ],
    [
     8,
     "battle_s3_10512_1_3-02"
    ],
    [
     9,
     "battle_s2_10512_1_4-01"
    ],
    [
     9,
     "battle_s3_10512_1_1-01"
    ],
    [
     9,
     "battle_s3_10512_1_2-02"
    ],
    [
     9,
     "battle_s3_10512_1_3-02"
    ],
    [
     10,
     "battle_s2_10512_1_2-01"
    ],
    [
     10,
     "battle_s2_10512_1_3-02"
    ],
    [
     11,
     "battle_s2_10512_1_4-01"
    ],
    [
     11,
     "battle_s3_10512_1_1-01"
    ],
    [
     11,
     "battle_s3_10512_1_2-01"
    ],
    [
     11,
     "battle_s3_10512_1_3"
    ],
    [
     11,
     "battle_s3_10512_1_3-01"
    ],
    [
     11,
     "battle_s3_10512_1_3-02"
    ],
    [
     11,
     "battle_s4_10512_2"
    ],
    [
     12,
     "battle_s2_10512_1_4-01"
    ],
    [
     16,
     "battle_s4_10512_1"
    ],
    [
     17,
     "battle_s2_10512_1_1-03"
    ],
    [
     17,
     "battle_s2_10512_1_1-04"
    ],
    [
     17,
     "battle_s3_10512_1_3-05"
    ],
    [
     37,
     "battle_s2_10512_1_2-02"
    ]
   ]
  }
 ],
 "10513": [
  {
   "bundle": "ce231d1236f5b8000d1cb474b38b91d2aae4989555d4aba736223af65c39e915",
   "name": "10513_Meursault_CassettiAppearance",
   "pair": [
    "d30aeec11d9b6542d4c648bef4f9b9b1",
    "c50cb40bd945241dadec6e46d3d1e7e0"
   ],
   "voice": [
    [
     7,
     "battle_s2_10513_1_1-01"
    ],
    [
     7,
     "battle_s2_10513_1_1-03"
    ],
    [
     8,
     "battle_s2_10513_1_1"
    ],
    [
     8,
     "battle_s2_10513_1_2-01"
    ],
    [
     9,
     "battle_s3_10513_1_3"
    ],
    [
     9,
     "battle_s3_10513_1_4"
    ],
    [
     10,
     "battle_s2_10513_1_1-03"
    ],
    [
     10,
     "battle_s2_10513_1_2-03"
    ],
    [
     11,
     "battle_s3_10513_1_1"
    ],
    [
     11,
     "battle_s3_10513_1_2"
    ],
    [
     11,
     "battle_s3_10513_1_3"
    ],
    [
     17,
     "battle_s2_10513_1_1-01"
    ],
    [
     17,
     "battle_s2_10513_1_1-03"
    ],
    [
     17,
     "battle_s2_10513_1_2"
    ],
    [
     37,
     "battle_s2_10513_1_2-02"
    ]
   ]
  }
 ],
 "10514": [
  {
   "bundle": "3534eee8aab0cd6796b5733474cd90e3281f3b16e97fe77c267b34eed89341eb",
   "name": "10514_Meursault_HornetAppearance",
   "pair": [
    "f1a67ab3f56ddbbc9b3ebfa3cb8a0d13",
    "ad7822f0a83460e5a33bdf912a3a6e76"
   ],
   "voice": [
    [
     7,
     "battle_s2_10514_1_1"
    ],
    [
     8,
     "battle_special_10514_4"
    ],
    [
     8,
     "battle_special_10514_5"
    ],
    [
     9,
     "battle_special_10514_6-1"
    ],
    [
     9,
     "battle_special_10514_6-2"
    ],
    [
     9,
     "battle_special_10514_6-3"
    ],
    [
     9,
     "battle_special_10514_6-4"
    ],
    [
     15,
     "battle_special_10514_4"
    ],
    [
     15,
     "battle_special_10514_5"
    ],
    [
     16,
     "battle_s3_10514_1_1"
    ],
    [
     16,
     "battle_special_10514_6-1"
    ],
    [
     16,
     "battle_special_10514_6-2"
    ],
    [
     16,
     "battle_special_10514_6-3"
    ],
    [
     17,
     "battle_s2_10514_1_1-02"
    ],
    [
     17,
     "battle_s2_10514_1_1-03"
    ],
    [
     17,
     "battle_s2_10514_1_2-02"
    ],
    [
     37,
     "battle_s2_10514_1_1-02"
    ]
   ]
  }
 ],
 "10515": [
  {
   "bundle": "89b6a2e8501143af9dc1037c2e1f66413004c1f69eadea9827996ef7a7e58bfe",
   "name": "10515_Meursault_RingFinger_Fauvism_BearAppearance",
   "pair": [
    "076cb6141d6fcd79358817a77dbd0974",
    "6c9f020d38a27ea028b319b8b7e07c50"
   ],
   "voice": [
    [
     7,
     "battle_s2_10515_1_1-01"
    ],
    [
     7,
     "battle_s2_10515_1_2"
    ],
    [
     8,
     "battle_s2_10515_1_1-02"
    ],
    [
     8,
     "battle_s2_10515_1_1-06"
    ],
    [
     8,
     "battle_s3_10515_1_5"
    ],
    [
     9,
     "battle_s3_10515_1_1"
    ],
    [
     9,
     "battle_s3_10515_1_2"
    ],
    [
     9,
     "battle_special_10515_1"
    ],
    [
     10,
     "battle_s3_10515_1_3-02"
    ],
    [
     10,
     "battle_s3_10515_1_5-01"
    ],
    [
     17,
     "battle_s3_10515_1_3-01"
    ],
    [
     17,
     "battle_s3_10515_1_3-03"
    ],
    [
     37,
     "battle_s2_10515_1_1-06"
    ]
   ]
  }
 ],
 "10601": [
  {
   "bundle": "39532e0e6ee30d15cf006219ce3d2935138cadab3e3cdf541e55a34f4648cfba",
   "name": "10601_Honglu_BaseAppearance",
   "pair": [
    "77e7f9902f6efe5a0159af112f535714",
    "82d22636e7e4f56ca381aa16703d09aa"
   ],
   "voice": [
    [
     8,
     "battle_s2_10601_1"
    ],
    [
     9,
     "battle_s3_10601_1_1"
    ],
    [
     9,
     "battle_s3_10601_1_2"
    ]
   ]
  }
 ],
 "10602": [
  {
   "bundle": "39532e0e6ee30d15cf006219ce3d2935138cadab3e3cdf541e55a34f4648cfba",
   "name": "10602_Honglu_BlackCloudAppearance",
   "pair": [
    "77e7f9902f6efe5a0159af112f535714",
    "82d22636e7e4f56ca381aa16703d09aa"
   ],
   "voice": [
    [
     8,
     "battle_s2_10602_1_1"
    ],
    [
     8,
     "battle_s2_10602_1_2"
    ],
    [
     9,
     "battle_s2_10602_1_2"
    ],
    [
     9,
     "battle_s3_10602_1_1"
    ],
    [
     9,
     "battle_s3_10602_1_2"
    ]
   ]
  }
 ],
 "10603": [
  {
   "bundle": "39532e0e6ee30d15cf006219ce3d2935138cadab3e3cdf541e55a34f4648cfba",
   "name": "10603_Honglu_ConconAppearance",
   "pair": [
    "77e7f9902f6efe5a0159af112f535714",
    "82d22636e7e4f56ca381aa16703d09aa"
   ],
   "voice": [
    [
     8,
     "battle_s2_10603_1_1"
    ],
    [
     8,
     "battle_s2_10603_1_2"
    ],
    [
     8,
     "battle_s2_10603_1_3"
    ],
    [
     9,
     "battle_s3_10603_1"
    ]
   ]
  }
 ],
 "10604": [
  {
   "bundle": "39532e0e6ee30d15cf006219ce3d2935138cadab3e3cdf541e55a34f4648cfba",
   "name": "10604_Honglu_LiuAssoAppearance",
   "pair": [
    "77e7f9902f6efe5a0159af112f535714",
    "82d22636e7e4f56ca381aa16703d09aa"
   ],
   "voice": [
    [
     7,
     "battle_s2_10604_1_2-01"
    ],
    [
     8,
     "battle_s2_10604_1_1"
    ],
    [
     8,
     "battle_s2_10604_1_2"
    ],
    [
     9,
     "battle_s3_10604_1_1"
    ],
    [
     9,
     "battle_s3_10604_1_2"
    ],
    [
     9,
     "battle_s3_10604_1_3"
    ]
   ]
  }
 ],
 "10605": [
  {
   "bundle": "31773bb7388c0a383c3b4965ca1007c5e00b5a1ae81e2efbaed1f184a70f2355",
   "name": "10605_Honglu_KsuitAppearance",
   "pair": [
    "7893381b3bce8aa099ee3c1028975125",
    "cb1bb152f99d7c4a25cae40fb47dccf9"
   ],
   "voice": [
    [
     8,
     "battle_s2_10605_1_1"
    ],
    [
     8,
     "battle_s2_10605_1_2"
    ],
    [
     9,
     "battle_s3_10605_1_1"
    ],
    [
     9,
     "battle_s3_10605_1_2"
    ]
   ]
  }
 ],
 "10606": [
  {
   "bundle": "dd0f085f1a653acf0ec483c4ba2b00ba7707316d94713ae48ce1234fdf351a7d",
   "name": "10606_Honglu_WCorpAppearance",
   "pair": [
    "035f6151cd64a45b986b21384a449578",
    "cd5350d00d4ca1a4526114d965d41f43"
   ],
   "voice": [
    [
     7,
     "battle_s2_10606_1-01"
    ],
    [
     8,
     "battle_s2_10606_1-02"
    ],
    [
     8,
     "battle_s3_10606_1_1-01"
    ],
    [
     9,
     "battle_s2_10606_1-04"
    ],
    [
     9,
     "battle_s3_10606_1_1"
    ],
    [
     9,
     "battle_s3_10606_1_2-02"
    ],
    [
     9,
     "battle_s3_10606_1_3-02"
    ]
   ]
  }
 ],
 "10607": [
  {
   "bundle": "6d33e1bd2397a07057fbde952c0d092bb1d5ebb8e499d9eced8fbf70904cd7ba",
   "name": "10607_Honglu_TaeinAppearance",
   "pair": [
    "1751def15cec4a35c5d3e7ebe4cc5216",
    "ef3045d62bf683d8bd4040e57867f229"
   ],
   "voice": [
    [
     8,
     "battle_s2_10607_1"
    ],
    [
     9,
     "battle_s3_10607_1_1"
    ],
    [
     9,
     "battle_s3_10607_1_3"
    ],
    [
     9,
     "battle_s3_10607_1_3-01"
    ]
   ]
  }
 ],
 "10608": [
  {
   "bundle": "0181a711c1b743ab03fc7f4f4847779fd6e3be09fe8178b667b1e95f133badcf",
   "name": "10608_Honglu_Dieci_Appearance",
   "pair": [
    "b59df3e603dd7d6266c82239a7daac7c",
    "d2da5067eac3e7d3a0c10e4f1404fdfc"
   ],
   "voice": [
    [
     7,
     "battle_s2_10608_1_1"
    ],
    [
     7,
     "battle_s3_10608_1_2"
    ],
    [
     7,
     "battle_s3_10608_1_2-02"
    ],
    [
     8,
     "battle_s2_10608_1_1"
    ],
    [
     8,
     "battle_s3_10608_1_2-01"
    ],
    [
     9,
     "battle_s2_10608_1_2"
    ],
    [
     9,
     "battle_s3_10608_1_1-01"
    ],
    [
     9,
     "battle_s3_10608_1_3"
    ],
    [
     17,
     "battle_s3_10608_1_2-03"
    ]
   ]
  }
 ],
 "10609": [
  {
   "bundle": "62831098de3257351c669f1674c21c02fbc0307a9de288a1dc4c9536bb06f886",
   "name": "10609_Honglu_YurodivyAppearance",
   "pair": [
    "276f9b1fc772820506bf76fd41f526b8",
    "244cc3b259625f5d44b38926220d1033"
   ],
   "voice": [
    [
     7,
     "battle_s2_10609_1_1_1"
    ],
    [
     7,
     "battle_s2_10609_1_1_2"
    ],
    [
     8,
     "battle_s2_10609_1_1_3-02"
    ],
    [
     8,
     "battle_s3_10609_1_1_1"
    ],
    [
     8,
     "battle_s3_10609_1_5_2"
    ],
    [
     9,
     "battle_s2_10609_1_1_3"
    ],
    [
     9,
     "battle_s3_10609_1_2_4"
    ],
    [
     9,
     "battle_s3_10609_1_3_4"
    ],
    [
     17,
     "battle_s3_10609_1_3_2"
    ]
   ]
  }
 ],
 "10610": [
  {
   "bundle": "d79ac854c1eaca08b16ecbc593ec1bd6e9461ea06bfe9371bc16b486cb679cf1",
   "name": "10610_Honglu_BloodfiendHunterAppearance",
   "pair": [
    "46dc555fea9904d734039a5dc60ca8e2",
    "e3c894d7cb3032b6d415d5c099e19608"
   ],
   "voice": [
    [
     7,
     "battle_s2_10610_1_1"
    ],
    [
     7,
     "battle_s2_10610_1_2"
    ],
    [
     8,
     "battle_s2_10610_1_2-02"
    ],
    [
     8,
     "battle_s3_10610_1_2"
    ],
    [
     9,
     "battle_s3_10610_1_1"
    ],
    [
     9,
     "battle_s3_10610_1_3-01"
    ],
    [
     9,
     "battle_s3_10610_1_4"
    ],
    [
     17,
     "battle_s2_10610_1_1-02"
    ],
    [
     17,
     "battle_s2_10610_1_2-03"
    ],
    [
     17,
     "battle_s3_10610_1_1-01"
    ]
   ]
  }
 ],
 "10611": [
  {
   "bundle": "a2ad6a129afdb0c08aedf36c4a477434affbb3c3b0c1497baa80ae24b298d280",
   "name": "10611_Honglu_FullStopAppearance",
   "pair": [
    "52cdb00e2eb95e24cbc4ae74ceaa3ec6",
    "59cabe133a5ca02c51db358efa4e06dc"
   ],
   "voice": [
    [
     7,
     "battle_s2_10611_1_1"
    ],
    [
     7,
     "battle_s2_10611_1_1-01"
    ],
    [
     7,
     "battle_s2_10611_1_1-02"
    ],
    [
     8,
     "battle_s2_10611_1_1-01"
    ],
    [
     8,
     "battle_s2_10611_1_1-02"
    ],
    [
     8,
     "battle_s2_10611_1_2-03"
    ],
    [
     8,
     "battle_s2_10611_1_4-01"
    ],
    [
     8,
     "battle_special_10611_2_2"
    ],
    [
     9,
     "battle_s2_10611_1_1-03"
    ],
    [
     9,
     "battle_s3_10611_1-01"
    ],
    [
     9,
     "battle_s3_10611_1-01-1"
    ],
    [
     9,
     "battle_s3_10611_1-02-1"
    ],
    [
     9,
     "battle_special_10611_2_1-01"
    ],
    [
     10,
     "battle_s2_10611_1_1"
    ],
    [
     10,
     "battle_s2_10611_1_2-03"
    ],
    [
     10,
     "battle_s2_10611_1_4"
    ],
    [
     11,
     "battle_s2_10611_1_1"
    ],
    [
     11,
     "battle_s2_10611_1_2-03"
    ],
    [
     11,
     "battle_s2_10611_1_4-01"
    ],
    [
     11,
     "battle_special_10611_2_2"
    ],
    [
     12,
     "battle_s2_10611_1_1-03"
    ],
    [
     12,
     "battle_s3_10611_1-01"
    ],
    [
     12,
     "battle_s3_10611_1-01-1"
    ],
    [
     12,
     "battle_s3_10611_1-02-1"
    ],
    [
     12,
     "battle_special_10611_2_1-01"
    ],
    [
     15,
     "battle_s2_10611_1_4-01"
    ],
    [
     15,
     "battle_s3_10611_1_4"
    ],
    [
     16,
     "battle_special_10611_4-01"
    ],
    [
     17,
     "battle_s2_10611_1_1"
    ],
    [
     17,
     "battle_s2_10611_1_4-02"
    ],
    [
     37,
     "battle_s2_10611_1_4-02"
    ],
    [
     37,
     "battle_s3_10611_1_3-02"
    ],
    [
     37,
     "battle_s3_10611_1_4-01"
    ]
   ]
  }
 ],
 "10612": [
  {
   "bundle": "78d9512c4d8c1d065f7f154803e273e9e17697be673819d4c50e72b1eebc8ed6",
   "name": "10612_Honglu_RCorpAppearance",
   "pair": [
    "f74ad9a9a75113a4fbfaa15fe438af90",
    "92e10caff79799769ea0bb8c50f38a6f"
   ],
   "voice": [
    [
     7,
     "battle_s2_10612_1"
    ],
    [
     7,
     "battle_s3_10612_1-03"
    ],
    [
     8,
     "battle_s2_10612_1-02"
    ],
    [
     8,
     "battle_s2_10612_1-03"
    ],
    [
     9,
     "battle_s3_10612_1"
    ],
    [
     17,
     "battle_s2_10612_1-05"
    ],
    [
     17,
     "battle_s3_10612_1-01"
    ],
    [
     17,
     "battle_s3_10612_1-02"
    ]
   ]
  }
 ],
 "10613": [
  {
   "bundle": "23af3561ab36a368f161bef9c20fc5554f853236c5d9f0d7ec59efd188ae157f",
   "name": "10613_Honglu_JiaqiuAppearance",
   "pair": [
    "c5a88905e63b22a743f0dd9d36c2e75d",
    "6974d70f55a2d6f1e5d35ddfe11b1d7e"
   ],
   "voice": [
    [
     7,
     "battle_s2_10613_1_2"
    ],
    [
     7,
     "battle_s2_10613_1_3"
    ],
    [
     8,
     "battle_s2_10613_1_3-02"
    ],
    [
     8,
     "battle_s2_10613_1_4"
    ],
    [
     8,
     "battle_s3-1_10613_1_1"
    ],
    [
     11,
     "battle_s2_10613_1_1"
    ],
    [
     11,
     "battle_s2_10613_1_4-01"
    ],
    [
     11,
     "battle_s2_10613_1_5"
    ],
    [
     17,
     "battle_s2_10613_1_2-01"
    ],
    [
     17,
     "battle_s2_10613_1_3-01"
    ],
    [
     17,
     "battle_s2_10613_1_3-03"
    ],
    [
     37,
     "battle_s2_10613_1_3"
    ],
    [
     37,
     "battle_s2_10613_1_3-02"
    ],
    [
     37,
     "battle_s2_10613_1_4"
    ]
   ]
  }
 ],
 "10614": [
  {
   "bundle": "c44e8c5403924a00c0927d00981e570e6600eceafecd9807f540bd851a8c9d01",
   "name": "10614_Honglu_RingFinger_FatherAppearance",
   "pair": [
    "f87793797587a593e184126430002ea1",
    "248322222180e29f13e7c12dc4c164d1"
   ],
   "voice": [
    [
     7,
     "battle_s2_10614_1_1"
    ],
    [
     7,
     "battle_s2_10614_1_2"
    ],
    [
     8,
     "battle_s2_10614_1_1-01"
    ],
    [
     8,
     "battle_s2_10614_1_2"
    ],
    [
     8,
     "battle_s3_10614_1_1"
    ],
    [
     9,
     "battle_s3_10614_1_2"
    ],
    [
     10,
     "battle_special_10614_2"
    ],
    [
     11,
     "battle_special_10614_3"
    ],
    [
     12,
     "battle_s2_10614_1_1-02"
    ],
    [
     12,
     "battle_s2_10614_1_2-02"
    ],
    [
     12,
     "battle_s2_10614_1_3-01"
    ],
    [
     12,
     "battle_special_10614_4"
    ],
    [
     12,
     "battle_special_10614_4-1"
    ],
    [
     13,
     "battle_special_10614_7"
    ],
    [
     17,
     "battle_s2_10614_1_1"
    ],
    [
     17,
     "battle_s2_10614_1_1-01"
    ],
    [
     37,
     "battle_s2_10614_1_1-02"
    ]
   ]
  }
 ],
 "10615": [
  {
   "bundle": "e0f38376554e99320e3d5e677e4e60cd49b392e21eb38cd6d82063ef8b25d6e3",
   "name": "10615_Honglu_Scorp_SlaveHunterAppearance",
   "pair": [
    "a5b62434547fce5c8aebac869eea693d",
    "21401ee4e146e20aea4cfc68627bee33"
   ],
   "voice": [
    [
     7,
     "battle_s2_10615_1_1"
    ],
    [
     7,
     "battle_s2_10615_1_1-04"
    ],
    [
     7,
     "battle_s2_10615_1_3-01"
    ],
    [
     8,
     "battle_s2_10615_1_1-01"
    ],
    [
     8,
     "battle_s2_10615_1_1-04"
    ],
    [
     8,
     "battle_s2_10615_1_2"
    ],
    [
     8,
     "battle_s2_10615_1_3-02"
    ],
    [
     9,
     "battle_s2_10615_1_2-01"
    ],
    [
     9,
     "battle_s3_10615_1_1"
    ],
    [
     9,
     "battle_s3_10615_1_2"
    ],
    [
     9,
     "battle_s3_10615_1_3-03"
    ],
    [
     10,
     "battle_s2_10615_1_2-01"
    ],
    [
     17,
     "battle_s2_10615_1_1-01"
    ],
    [
     17,
     "battle_s2_10615_1_1-04"
    ],
    [
     37,
     "battle_s2_10615_1_3-01"
    ],
    [
     37,
     "battle_s2_10615_1_3-04"
    ]
   ]
  }
 ],
 "10616": [
  {
   "bundle": "ececd9d7b9344b1707d42b6c32b34f14ecf1f3184010ea5176e0f9b9a93b37ab",
   "name": "10616_Honglu_Cinq_EastAppearance",
   "pair": [
    "a369852da2bafb471ddfe1699078616f",
    "f528752b624ebc626c43f9d39d91f58d"
   ],
   "voice": [
    [
     7,
     "battle_s1_10616_1_1"
    ],
    [
     7,
     "battle_s1_10616_1_2"
    ],
    [
     7,
     "battle_s1_10616_1_2-01"
    ],
    [
     8,
     "battle_s1_10616_1_1-01"
    ],
    [
     8,
     "battle_s2_10616_1_1"
    ],
    [
     8,
     "battle_s2_10616_1_3-01"
    ],
    [
     8,
     "battle_s2_10616_1_3-02"
    ],
    [
     9,
     "battle_s2_10616_1_3-03"
    ],
    [
     9,
     "battle_s2_10616_1_4"
    ],
    [
     9,
     "battle_s3_10616_1_1"
    ],
    [
     17,
     "battle_s2_10616_1_4-01"
    ],
    [
     17,
     "battle_s2_10616_1_4-02"
    ],
    [
     17,
     "battle_s2_10616_1_4-03"
    ]
   ]
  }
 ],
 "10617": [
  {
   "bundle": "de7751ad021c66c1ceadabcea3a6026c29e9ab0ba6972c3765dbd9e86e0d6df8",
   "name": "10617_Honglu_3F_FloorManagerAppearance",
   "pair": [
    "2e86431d2428a5cec9fac0d3d2e261cf",
    "4b3317f507ad038b79fdeaa538d6c0cb"
   ],
   "voice": [
    [
     7,
     "battle_s2_10617_1_1-04"
    ],
    [
     7,
     "battle_s2_10617_1_2-04"
    ],
    [
     8,
     "battle_s2_10617_1_1"
    ],
    [
     8,
     "battle_s2_10617_1_2-01"
    ],
    [
     9,
     "battle_s3_10617_1_1"
    ],
    [
     9,
     "battle_s3_10617_1_2"
    ],
    [
     9,
     "battle_s3_10617_2_1"
    ],
    [
     10,
     "battle_s2_10617_1_1-02"
    ],
    [
     10,
     "battle_s2_10617_1_2-01"
    ],
    [
     10,
     "battle_s2_10617_2_1"
    ],
    [
     11,
     "battle_s2_10617_1_1-04"
    ],
    [
     11,
     "battle_s2_10617_1_2-04"
    ],
    [
     17,
     "battle_s2_10617_1_1-01"
    ],
    [
     17,
     "battle_s2_10617_1_1-04"
    ],
    [
     17,
     "battle_s2_10617_1_2-04"
    ],
    [
     37,
     "battle_s2_10617_1_1-03"
    ]
   ]
  }
 ],
 "10701": [
  {
   "bundle": "3c64ae1d28a6f249b237012c8dfae854d0907a061e0ad097e132fb0f52417967",
   "name": "10701_Heathclif_BaseAppearance",
   "pair": [
    "c7c5422dfb23b066db505135e4770a87",
    "2c749be1dee592f1ad1a08be9eb3a9f0"
   ],
   "voice": [
    [
     8,
     "battle_s2_10702_1_1"
    ],
    [
     8,
     "battle_s3_10701_1_2"
    ],
    [
     9,
     "battle_s3_10701_1_3"
    ],
    [
     9,
     "battle_s3_10701_1_4"
    ],
    [
     9,
     "battle_s3_10701_1_6"
    ]
   ]
  },
  {
   "bundle": "359b6b1a8c9c02a63fe40854c80552352900bc883a8e5af0a937bcec2e73be71",
   "name": "10701_Heathclif_Base_C6Appearance",
   "pair": [
    "63b7614ffa4c7ab80ec0759953acad0a",
    "835ddc50e3bea0f54bfd22fdfd2e37ea"
   ],
   "voice": [
    [
     8,
     "battle_s2_10702_1_1"
    ],
    [
     8,
     "battle_s3_10701_1_2"
    ],
    [
     9,
     "battle_s3_10701_1_3"
    ],
    [
     9,
     "battle_s3_10701_1_4"
    ],
    [
     9,
     "battle_s3_10701_1_6"
    ]
   ]
  }
 ],
 "10702": [
  {
   "bundle": "3c64ae1d28a6f249b237012c8dfae854d0907a061e0ad097e132fb0f52417967",
   "name": "10702_Heathclif_4Appearance",
   "pair": [
    "c7c5422dfb23b066db505135e4770a87",
    "2c749be1dee592f1ad1a08be9eb3a9f0"
   ],
   "voice": [
    [
     8,
     "battle_s2_10702_1_1"
    ],
    [
     8,
     "battle_s2_10702_1_2"
    ],
    [
     9,
     "battle_s3_10702_1_1"
    ],
    [
     9,
     "battle_s3_10702_1_2"
    ]
   ]
  }
 ],
 "10703": [
  {
   "bundle": "3c64ae1d28a6f249b237012c8dfae854d0907a061e0ad097e132fb0f52417967",
   "name": "10703_Heathclif_RCorpAppearance",
   "pair": [
    "c7c5422dfb23b066db505135e4770a87",
    "2c749be1dee592f1ad1a08be9eb3a9f0"
   ],
   "voice": [
    [
     8,
     "battle_s2_10703_1_1"
    ],
    [
     9,
     "battle_s2_10703_1_2"
    ],
    [
     9,
     "battle_s3_10703_1_1"
    ],
    [
     9,
     "battle_s3_10703_1_2"
    ],
    [
     9,
     "battle_s3_10703_1_3"
    ]
   ]
  }
 ],
 "10704": [
  {
   "bundle": "1c288edd7234e8e5d0ec519deb2d28292ed9838d8dcb9ca73f57f3baea009563",
   "name": "10704_Heathclif_NCorpAppearance",
   "pair": [
    "15ad918cdd13669dca148334ecca4686",
    "02ec33c6a845ad145b7c5b6c48739715"
   ],
   "voice": [
    [
     8,
     "battle_s2_10704_1"
    ],
    [
     9,
     "battle_s3_10704_1_1"
    ],
    [
     9,
     "battle_s3_10704_1_2"
    ]
   ]
  }
 ],
 "10705": [
  {
   "bundle": "ddfaa3c2a18cf2d4634c08326ed82afe5d35d2fdfaf6a83c26419b08ba167080",
   "name": "10705_Heathclif_WolfoxAppearance",
   "pair": [
    "bd1847203bae2a9de261e596f8d3793a",
    "cb6c8b764e819891793207f5636afd54"
   ],
   "voice": [
    [
     8,
     "battle_s2_10705_1_1-01"
    ],
    [
     8,
     "battle_s2_10705_1_2"
    ],
    [
     8,
     "battle_s2_10705_1_3"
    ],
    [
     9,
     "battle_s2_10705_1_1"
    ],
    [
     9,
     "battle_s2_10705_1_3-01"
    ],
    [
     9,
     "battle_s3_10705_1_1"
    ]
   ]
  }
 ],
 "10706": [
  {
   "bundle": "6235102fa7644ff71067cb4bb66daaf33e7ce4897cc9e3cb9e4a2f5039d77d2e",
   "name": "10706_Heathclif_SevenAppearance",
   "pair": [
    "9ebac3c5edf2dc65133e23848e74a45e",
    "fee60d7398dc066e8eeb026dcf9d3a7e"
   ],
   "voice": [
    [
     7,
     "battle_s2_10706_1_1"
    ],
    [
     7,
     "battle_s2_10706_1_3-02"
    ],
    [
     8,
     "battle_s3_10706_1_1-02"
    ],
    [
     9,
     "battle_s3_10706_1_1-01"
    ],
    [
     9,
     "battle_s3_10706_1_3-02"
    ],
    [
     9,
     "battle_s3_10706_1_4-02"
    ]
   ]
  }
 ],
 "10707": [
  {
   "bundle": "d24b4e409aba79d92bb4ad4b1f674f6bf5d6d8d34472f6f564427a86742f001c",
   "name": "10707_Heathclif_QueequegAppearance",
   "pair": [
    "51416dc3833c051cd1b5c03d8d137764",
    "219d5c90678ae7d641c4e7f94a154c65"
   ],
   "voice": [
    [
     7,
     "battle_s2_10707_1-11"
    ],
    [
     7,
     "battle_s2_10707_1-12"
    ],
    [
     8,
     "battle_s2_10707_1-10"
    ],
    [
     8,
     "battle_s2_10707_1-15"
    ],
    [
     8,
     "battle_s2_10707_1-16"
    ],
    [
     9,
     "battle_s2_10707_1-04"
    ],
    [
     9,
     "battle_s2_10707_1-17"
    ],
    [
     9,
     "battle_s2_10707_1-18"
    ],
    [
     9,
     "battle_s3_10707_1"
    ],
    [
     17,
     "battle_s2_10707_1-07"
    ]
   ]
  }
 ],
 "10708": [
  {
   "bundle": "0d270d6d823d7e94cc3c65f54b32c427f7b4ee730207c6aafa6c7cb5547c13b2",
   "name": "10708_Heathcliff_OufiAppearance",
   "pair": [
    "d6ca764084fcfb171765cd282a51dd16",
    "4f234ba4067e003d11b66bcb67dd1fe8"
   ],
   "voice": [
    [
     7,
     "battle_s2_10708_1_1"
    ],
    [
     7,
     "battle_s2_10708_1_2-01"
    ],
    [
     8,
     "battle_s2_10708_1_1-04"
    ],
    [
     8,
     "battle_s2_10708_1_2-02"
    ],
    [
     9,
     "battle_s2_10708_1_2-04"
    ],
    [
     9,
     "battle_s2_10708_2_2-01"
    ],
    [
     9,
     "battle_s2_10708_2_3-01"
    ],
    [
     9,
     "battle_s3_10708_1_1"
    ],
    [
     17,
     "battle_s2_10708_1_1-01"
    ]
   ]
  }
 ],
 "10709": [
  {
   "bundle": "9b18676cb213a9ba00d3f258051f9b6836acf0359deac2b92cee9c60c7da58e6",
   "name": "10709_Heathclif_CyborgFixerAppearance",
   "pair": [
    "6f2765781ca50421ff0fc087e4270632",
    "b9571dbcb53a0dba3608fa6cdfb26196"
   ],
   "voice": [
    [
     7,
     "battle_s2_10709_1_1"
    ],
    [
     7,
     "battle_s3_10709_1_4-03"
    ],
    [
     8,
     "battle_s2_10709_1_3-01"
    ],
    [
     8,
     "battle_s2_10709_1_3-02"
    ],
    [
     8,
     "battle_s2_10709_1_4-02"
    ],
    [
     9,
     "battle_s3_10709_1_1"
    ],
    [
     9,
     "battle_s3_10709_1_1-04"
    ],
    [
     9,
     "battle_s3_10709_1_2-04"
    ],
    [
     9,
     "battle_s3_10709_1_3-01"
    ],
    [
     9,
     "battle_s3_10709_1_4-04"
    ],
    [
     17,
     "battle_s3_10709_1_3"
    ],
    [
     17,
     "battle_s3_10709_1_3-01"
    ]
   ]
  }
 ],
 "10710": [
  {
   "bundle": "191373e1ba7f8e12eda1fae8b4f30c7537d1328ca06d7a01a032b41ec079f023",
   "name": "10710_Heathclif_WHuntAppearance",
   "pair": [
    "d51f4bb8c745d63a0ff1cf55234415b6",
    "7ff53717f44b240a3830bdb933fbb16b"
   ],
   "voice": [
    [
     7,
     "battle_s2_10710_1_1"
    ],
    [
     7,
     "battle_s2_10710_1_2"
    ],
    [
     8,
     "battle_s2_10710_1_1_txt-01"
    ],
    [
     8,
     "battle_s3_10710_1_1"
    ],
    [
     8,
     "battle_s4_8173_1-02"
    ],
    [
     9,
     "battle_s3_10710_1_1_txt"
    ],
    [
     9,
     "battle_s3_10710_1_1_txt-01"
    ],
    [
     9,
     "battle_s4_8173_1"
    ],
    [
     10,
     "battle_s3_10710_large_2"
    ],
    [
     10,
     "battle_s3_10710_large_3"
    ],
    [
     11,
     "battle_s2_10710_1_2"
    ],
    [
     17,
     "battle_s2_10710_1_1-01"
    ],
    [
     17,
     "battle_s2_10710_1_2-01"
    ],
    [
     17,
     "battle_s3_10710_1_1-01"
    ],
    [
     37,
     "battle_s0_10710_4"
    ],
    [
     37,
     "battle_s2_8173_3-09"
    ]
   ]
  },
  {
   "bundle": "191373e1ba7f8e12eda1fae8b4f30c7537d1328ca06d7a01a032b41ec079f023",
   "name": "10710_Heathclif_WHunt_RideAppearance",
   "pair": [
    "d51f4bb8c745d63a0ff1cf55234415b6",
    "7ff53717f44b240a3830bdb933fbb16b"
   ],
   "voice": [
    [
     7,
     "battle_s2_10710_1_1"
    ],
    [
     7,
     "battle_s2_10710_1_2"
    ],
    [
     8,
     "battle_s2_10710_ride_1"
    ],
    [
     8,
     "battle_s3_10710_1_1"
    ],
    [
     9,
     "battle_s3_10710_ride_4"
    ],
    [
     9,
     "battle_s4_8173_1"
    ],
    [
     10,
     "battle_s3_10710_large_2"
    ],
    [
     10,
     "battle_s3_10710_large_3"
    ],
    [
     17,
     "battle_s2_10710_1_1-01"
    ],
    [
     17,
     "battle_s2_10710_1_2-01"
    ],
    [
     17,
     "battle_s3_10710_1_1-01"
    ],
    [
     37,
     "battle_s0_10710_4"
    ],
    [
     37,
     "battle_s2_8173_3-09"
    ]
   ]
  }
 ],
 "10711": [
  {
   "bundle": "9707578e8c1dbf7b53be8275f181fe733a2c8458d9b58e2b46892551307b5e89",
   "name": "10711_Heathcliff_TamakiAppearance",
   "pair": [
    "de7047e0c66a86e2f6bf38c9115b7ba7",
    "b678246dc43e654894559e45d90fd715"
   ],
   "voice": [
    [
     7,
     "battle_s2_10711_1_1"
    ],
    [
     8,
     "battle_s2_10711_1_1-03"
    ],
    [
     8,
     "battle_s2_10711_1_2-03"
    ],
    [
     8,
     "battle_s2_10711_1_2-05"
    ],
    [
     9,
     "battle_s2_10711_1_1-04"
    ],
    [
     9,
     "battle_s2_10711_1_2-02"
    ],
    [
     9,
     "battle_s3_10711_1_2-01"
    ],
    [
     10,
     "battle_s3_10711_1_1"
    ],
    [
     17,
     "battle_s2_10711_1_1-06"
    ],
    [
     20,
     "battle_s2_10711_1_1-04"
    ],
    [
     21,
     "battle_s2_10711_1_1-01"
    ]
   ]
  }
 ],
 "10712": [
  {
   "bundle": "155170dad07366a262bf68e88ce877ca30620aca18d73190c9919ab140a012b8",
   "name": "10712_Heathclif_KurokumoAppearance",
   "pair": [
    "09e2e7883f69a0ac4286428054e1cd90",
    "15c55af8ba9311c8520abfc6118471ca"
   ],
   "voice": [
    [
     7,
     "battle_s2_10712_1_1-01"
    ],
    [
     7,
     "battle_s2_10712_1_2"
    ],
    [
     8,
     "battle_s2_10712_1_2-01"
    ],
    [
     8,
     "battle_s3_10712_1_2-03"
    ],
    [
     9,
     "battle_s2_10712_1_1-02"
    ],
    [
     9,
     "battle_s3_10712_1_2-01"
    ],
    [
     9,
     "battle_s3_10712_1_4"
    ],
    [
     10,
     "battle_s2_10712_1_1-01"
    ],
    [
     10,
     "battle_s2_10712_1_2-01"
    ],
    [
     10,
     "battle_s2_10712_1_2-03"
    ],
    [
     17,
     "battle_s3_10712_1_1-03"
    ],
    [
     17,
     "battle_s3_10712_1_3"
    ],
    [
     17,
     "battle_s3_10712_1_3-01"
    ],
    [
     37,
     "battle_s2_10712_1_2-02"
    ],
    [
     37,
     "battle_s3_10712_1_1-01"
    ]
   ]
  }
 ],
 "10713": [
  {
   "bundle": "d1fa18a16835f7aebe3c0d5d3cd8333aff8bf52fa5510073e1ae1f83e419242d",
   "name": "10713_Heathclif_WCorpAppearance",
   "pair": [
    "22c8a0661244512acf34fa67a2f0e720",
    "4273a3325093b9b22edee1e6189b9806"
   ],
   "voice": [
    [
     7,
     "battle_s2_10713_1_1"
    ],
    [
     7,
     "battle_s2_10713_1_2"
    ],
    [
     7,
     "battle_s2_10713_1_2-02"
    ],
    [
     7,
     "battle_s2_10713_1_3"
    ],
    [
     7,
     "battle_s2_10713_1_3-01"
    ],
    [
     8,
     "battle_s2_10713_1_1-02"
    ],
    [
     8,
     "battle_s2_10713_1_3"
    ],
    [
     8,
     "battle_s2_10713_1_3-02"
    ],
    [
     8,
     "battle_s2_10713_1_4"
    ],
    [
     8,
     "battle_s2_10713_1_5"
    ],
    [
     9,
     "battle_s2_10713_1_2-02"
    ],
    [
     9,
     "battle_s2_10713_1_3"
    ],
    [
     9,
     "battle_s2_10713_1_3-02"
    ],
    [
     9,
     "battle_s3_10713_1_1"
    ],
    [
     9,
     "battle_s3_10713_1_2"
    ],
    [
     9,
     "battle_s3_10713_1_5"
    ],
    [
     9,
     "battle_s3_10713_1_6"
    ],
    [
     17,
     "battle_s2_10713_1_2-02"
    ],
    [
     17,
     "battle_s2_10713_1_3-02"
    ],
    [
     17,
     "battle_s2_10713_1_4"
    ],
    [
     37,
     "battle_s2_10713_1_2-01"
    ],
    [
     37,
     "battle_s2_10713_1_2-02"
    ]
   ]
  }
 ],
 "10714": [
  {
   "bundle": "724d16c32a474aa49924ae9ad73ed55cd936a454e87b3cd226a72bcaf5e6bfb6",
   "name": "10714_Heathcliff_Heishou_YouAppearance",
   "pair": [
    "2fbffbf5961d61ecf7e5b0cba0070b1f",
    "c2d65c80665291b095ce9b7ab9b85fd4"
   ],
   "voice": [
    [
     7,
     "battle_s2_10714_1_1-01"
    ],
    [
     7,
     "battle_s2_10714_1_2-02"
    ],
    [
     8,
     "battle_s2_10714_1_1-02"
    ],
    [
     8,
     "battle_s2_10714_1_3-02"
    ],
    [
     9,
     "battle_s2_10714_1_3"
    ],
    [
     9,
     "battle_s3_10714_1_1"
    ],
    [
     10,
     "battle_s2_10714_1_2"
    ],
    [
     11,
     "battle_s3_10714_1_1"
    ],
    [
     11,
     "battle_special_10714_2-01"
    ],
    [
     11,
     "battle_special_10714_2-02"
    ],
    [
     17,
     "battle_s2_10714_1_2-01"
    ],
    [
     17,
     "battle_s2_10714_1_2-03"
    ],
    [
     17,
     "battle_s2_10714_1_3-01"
    ],
    [
     37,
     "battle_s2_10714_1_1"
    ],
    [
     37,
     "battle_s2_10714_1_3-03"
    ]
   ]
  }
 ],
 "10715": [
  {
   "bundle": "8c456fb1f459edd35b6996b76f1c0b295dd509b6bfe4dc7e6ac928b7f3c61cd0",
   "name": "10715_Heathcliff_MiddleFinger_RicardoAppearance",
   "pair": [
    "f7395b64abefabbd5af4bbb06ba1ad1e",
    "e328780cf44d768922a67947fe71aae8"
   ],
   "voice": [
    [
     7,
     "battle_s2_10715_1_1-01"
    ],
    [
     7,
     "battle_s2_10715_1_2-01"
    ],
    [
     7,
     "battle_s3_10715_1_1"
    ],
    [
     8,
     "battle_s2_10715_1_1-01"
    ],
    [
     8,
     "battle_s2_10715_1_1-02"
    ],
    [
     8,
     "battle_s2_10715_1_2-01"
    ],
    [
     9,
     "battle_s3_10715_1_5-02"
    ],
    [
     10,
     "battle_s2_10715_1_2"
    ],
    [
     10,
     "battle_s3_10715_1_3"
    ],
    [
     11,
     "battle_s2_10715_1_2-02"
    ],
    [
     11,
     "battle_s3_10715_1_2"
    ],
    [
     12,
     "battle_special_10715_2"
    ],
    [
     12,
     "battle_special_10715_2_1"
    ],
    [
     12,
     "battle_special_10715_2_2"
    ],
    [
     17,
     "battle_s2_10715_1_1-01"
    ],
    [
     17,
     "battle_s3_10715_1_1"
    ],
    [
     17,
     "battle_s3_10715_1_2"
    ],
    [
     37,
     "battle_s2_10715_1_1"
    ],
    [
     37,
     "battle_s2_10715_1_2"
    ],
    [
     37,
     "battle_special_10715_1_1"
    ]
   ]
  }
 ],
 "10716": [
  {
   "bundle": "031ada794d79e57e312cb07ab48cdcaf7a964bfef6f29986a153eb4ccb7bd8e7",
   "name": "10716_Heathcliff_Thumb_DiscipleAppearance",
   "pair": [
    "f9195854b4971f0444df6c2bdae8671c",
    "346a72dd98f702439efaf54239adf788"
   ],
   "voice": [
    [
     7,
     "battle_s2_10716_1_1"
    ],
    [
     7,
     "battle_s2_10716_1_1-01"
    ],
    [
     8,
     "battle_s2_10716_1_2"
    ],
    [
     8,
     "battle_s2_10716_1_2-01"
    ],
    [
     8,
     "battle_s2_10716_1_2-02"
    ],
    [
     9,
     "battle_s2_10716_1_1-02"
    ],
    [
     9,
     "battle_s2_10716_1_1-03"
    ],
    [
     9,
     "battle_s2_10716_1_3-02"
    ],
    [
     9,
     "battle_s3_10716_1_1-01"
    ],
    [
     9,
     "battle_s3_10716_1_1-02"
    ],
    [
     10,
     "battle_s3_10716_1_2"
    ],
    [
     10,
     "battle_s3_10716_1_2-01"
    ],
    [
     10,
     "battle_s3_10716_1_2-02"
    ],
    [
     11,
     "battle_s2_10716_1_3-02"
    ],
    [
     12,
     "battle_s2_10716_1_1-03"
    ],
    [
     12,
     "battle_s2_10716_1_2-01"
    ],
    [
     17,
     "battle_s2_10716_1_1-03"
    ],
    [
     17,
     "battle_s2_10716_1_2"
    ],
    [
     17,
     "battle_s2_10716_1_2-02"
    ],
    [
     37,
     "battle_s2_10716_1_2-02"
    ],
    [
     37,
     "battle_s2_10716_1_3-02"
    ]
   ]
  }
 ],
 "10717": [
  {
   "bundle": "742abc712fef7e0ed7b4acc51f1c82e01bdada7389d504eb0995bd8d97a8a606",
   "name": "10717_Heathcliff_Needle_KingAppearance",
   "pair": [
    "65fc77cef02d986d4d72e3a6eec5a8f9",
    "e34d3e00f5ad2e354a5dead2a8e6bef0"
   ],
   "voice": [
    [
     7,
     "battle_s1_10717_1_1"
    ],
    [
     7,
     "battle_s1_10717_1_2"
    ],
    [
     7,
     "battle_s1_10717_1_3"
    ],
    [
     8,
     "battle_s2_10717_1_1"
    ],
    [
     8,
     "battle_s2_10717_1_2"
    ],
    [
     9,
     "battle_s3_10717_1_1"
    ],
    [
     9,
     "battle_s3_10717_1_2"
    ],
    [
     9,
     "battle_s3_10717_1_3"
    ],
    [
     10,
     "10SV-100"
    ],
    [
     10,
     "battle_special_10717_3"
    ],
    [
     11,
     "battle_s1_10717_1_2"
    ],
    [
     17,
     "battle_s1_10717_1_1-02"
    ],
    [
     17,
     "battle_s1_10717_1_1-03"
    ],
    [
     17,
     "battle_s1_10717_1_2-02"
    ],
    [
     17,
     "battle_s1_10717_1_3-01"
    ],
    [
     37,
     "battle_s1_10717_1_3-02"
    ],
    [
     37,
     "battle_s1_10717_1_3-04"
    ]
   ]
  }
 ],
 "10801": [
  {
   "bundle": "58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38",
   "name": "10801_Ishmael_BaseAppearance",
   "pair": [
    "e4dfda646e9284b2bd9fe65df68bb82a",
    "bf348e480ccce8b25cdc92b84483b838"
   ],
   "voice": [
    [
     8,
     "battle_s2_10801_1"
    ],
    [
     9,
     "battle_s3_10801_1"
    ]
   ]
  }
 ],
 "10802": [
  {
   "bundle": "58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38",
   "name": "10802_Ishmael_RCorpAppearance",
   "pair": [
    "e4dfda646e9284b2bd9fe65df68bb82a",
    "bf348e480ccce8b25cdc92b84483b838"
   ],
   "voice": [
    [
     8,
     "battle_s2_10802_1_1"
    ],
    [
     8,
     "battle_s2_10802_1_2"
    ],
    [
     9,
     "battle_s3_10802_1_1"
    ],
    [
     9,
     "battle_s3_10802_1_2"
    ],
    [
     9,
     "battle_s3_10802_1_3"
    ]
   ]
  }
 ],
 "10803": [
  {
   "bundle": "58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38",
   "name": "10803_Ishmael_ShiAssoAppearance",
   "pair": [
    "e4dfda646e9284b2bd9fe65df68bb82a",
    "bf348e480ccce8b25cdc92b84483b838"
   ],
   "voice": [
    [
     8,
     "battle_s2_10803_1_1"
    ],
    [
     8,
     "battle_s2_10803_1_2"
    ],
    [
     8,
     "battle_s3_10803_1_2"
    ],
    [
     9,
     "battle_s3_10803_1_1"
    ],
    [
     9,
     "battle_s3_10803_1_2"
    ]
   ]
  }
 ],
 "10804": [
  {
   "bundle": "58139d84d7527e42285605f63d86b60273826d2669248e58f88f998645eb4d38",
   "name": "10804_Ishmael_LCCSodeAppearance",
   "pair": [
    "e4dfda646e9284b2bd9fe65df68bb82a",
    "bf348e480ccce8b25cdc92b84483b838"
   ],
   "voice": [
    [
     8,
     "battle_s2_10804_1"
    ],
    [
     8,
     "battle_s3_10804_1_1"
    ],
    [
     9,
     "battle_s3_10804_1_1"
    ],
    [
     9,
     "battle_s3_10804_1_2"
    ]
   ]
  }
 ],
 "10805": [
  {
   "bundle": "ce4fb3f2b3e4c0e959c67100ed16df3f4ebe021a4630dd2edf56014352239aa0",
   "name": "10805_Ishmeal_FairyAppearance",
   "pair": [
    "00bf0ad7974b4077acb42685e519beae",
    "d38939c561fdf626ee5aac906a274c79"
   ],
   "voice": [
    [
     8,
     "battle_s2_10805_1_1"
    ],
    [
     8,
     "battle_s2_10805_1_2"
    ],
    [
     9,
     "battle_s3_10805_1_1"
    ],
    [
     9,
     "battle_s3_10805_1_2"
    ]
   ]
  }
 ],
 "10806": [
  {
   "bundle": "e934a68275cc8ad6eaa8b0b4eaf4a17f7f4ed777305239a4dc1a48d14dd8ccc1",
   "name": "10806_Ishmael_LiuAppearance",
   "pair": [
    "5dbd4e6bea1a01587d3e09e57f1f61b3",
    "41aeb1d16125f692f23382f9b0b2a04c"
   ],
   "voice": [
    [
     7,
     "battle_s2_10806_1_2"
    ],
    [
     7,
     "battle_s3_10806_1_4-02"
    ],
    [
     8,
     "battle_s2_10806_1_2"
    ],
    [
     8,
     "battle_s3_10806_1_1-01"
    ],
    [
     8,
     "battle_s3_10806_1_4-01"
    ],
    [
     9,
     "battle_s2_10806_1_1"
    ],
    [
     9,
     "battle_s3_10806_1_3"
    ],
    [
     9,
     "battle_s3_10806_1_4"
    ],
    [
     9,
     "battle_s3_10806_1_5"
    ],
    [
     10,
     "battle_s3_10806_1_3-02"
    ]
   ]
  }
 ],
 "10807": [
  {
   "bundle": "b88d70e36a2abbecdade09542fcf65f1f722a407c2a8afe8f8632bd493a185ce",
   "name": "10807_Ishmael_molarAppearance",
   "pair": [
    "d20136a6c40864f1b4f722145ab5bb0c",
    "9b5a92cf9c5b04302ae6616fecf8f7ef"
   ],
   "voice": [
    [
     7,
     "battle_s2_10807_1_2"
    ],
    [
     8,
     "battle_s2_10807_1_1"
    ],
    [
     8,
     "battle_s2_10807_1_2-01"
    ],
    [
     9,
     "battle_s3_10807_1_1"
    ],
    [
     9,
     "battle_s3_10807_1_2"
    ]
   ]
  }
 ],
 "10808": [
  {
   "bundle": "ee15a5a7b4cebfc0beea13dbe6ebb859839b927aef53c66bfc5bd2ed2e47dddf",
   "name": "10808_Ishmael_AhabAppearance",
   "pair": [
    "5f6b588d93675218d7adc6eb34474417",
    "f864be1b715c6be72c79eebc13a225d5"
   ],
   "voice": [
    [
     7,
     "battle_s2_10808_1_1"
    ],
    [
     7,
     "battle_s2_10808_1_2-03"
    ],
    [
     8,
     "battle_s2_10808_1_1-01"
    ],
    [
     8,
     "battle_s2_10808_1_2-02"
    ],
    [
     9,
     "battle_s3_10808_1_1-01"
    ],
    [
     9,
     "battle_s3_10808_1_2"
    ],
    [
     9,
     "battle_s3_10808_1_2-02"
    ],
    [
     9,
     "battle_s3_10808_1_3"
    ],
    [
     9,
     "battle_s3_10808_1_3-01"
    ],
    [
     17,
     "battle_s2_10808_1_1-02"
    ],
    [
     23,
     "battle_s3_10808_1_2-03"
    ],
    [
     37,
     "battle_s2_10808_1_2-03"
    ]
   ]
  }
 ],
 "10809": [
  {
   "bundle": "70e3216bc3de901b5c3438cb4c110088892cdb61fb13bc04095e1ba1d5aabbfb",
   "name": "10809_Ishmael_MaidAppearance",
   "pair": [
    "3b7f50dfb5478634d7183362dc1d5693",
    "0514ffbe50f87b343bf475f4f609592b"
   ],
   "voice": [
    [
     7,
     "battle_s2_10809_1_1_1-01"
    ],
    [
     7,
     "battle_s2_10809_1_1_2-01"
    ],
    [
     8,
     "battle_s2_10809_1_1_1-03"
    ],
    [
     8,
     "battle_s3_10809_1_1_1-01"
    ],
    [
     8,
     "battle_s3_10809_1_1_3-01"
    ],
    [
     9,
     "battle_s3_10809_1_1_2"
    ],
    [
     9,
     "battle_s3_10809_1_1_3-02"
    ],
    [
     9,
     "battle_s3_10809_1_2_2"
    ],
    [
     17,
     "battle_s2_10809_1_1_2"
    ]
   ]
  }
 ],
 "10810": [
  {
   "bundle": "3ad36784e83a6f6c400c578c270b403a423aaf243b6f852fcdf60c633d8e7009",
   "name": "10810_Ishmael_ZweiAppearance",
   "pair": [
    "ca110920802aa43da195e7bc7ccda95e",
    "f22e4974c6b01d6aa187715a6cb1030e"
   ],
   "voice": [
    [
     7,
     "battle_s2_10810_1_1-01"
    ],
    [
     7,
     "battle_s3_10810_1_3"
    ],
    [
     8,
     "battle_s2_10810_1_1-02"
    ],
    [
     8,
     "battle_s2_10810_1_1-04"
    ],
    [
     8,
     "battle_s3_10810_1_3-01"
    ],
    [
     9,
     "battle_s2_10810_1_1-05"
    ],
    [
     9,
     "battle_s3_10810_1_3-02"
    ],
    [
     9,
     "battle_s3_10810_1_4-01"
    ],
    [
     17,
     "battle_s2_10810_1_1"
    ],
    [
     17,
     "battle_s3_10810_1_1-01"
    ],
    [
     17,
     "battle_s3_10810_1_2-01"
    ],
    [
     23,
     "battle_s3_10810_1_1-02"
    ],
    [
     37,
     "battle_g3_10810_1-02"
    ]
   ]
  }
 ],
 "10811": [
  {
   "bundle": "20dd37376626cba3424fbcbd54e32832ed6b167cdce80d35d3e78edc2ba3cb97",
   "name": "10811_Ishmael_kurokumoAppearance",
   "pair": [
    "a5df63839f58ce44ac3ee441dec5e0b3",
    "b348ecf86a19edff88e3e89acbe71510"
   ],
   "voice": [
    [
     7,
     "battle_s2_10811_1_1-01"
    ],
    [
     7,
     "battle_s3_10811_1_0-03"
    ],
    [
     8,
     "battle_s2_10811_1_2-01"
    ],
    [
     8,
     "battle_s3_10811_1_2-02"
    ],
    [
     9,
     "battle_s3_10811_1_1-01"
    ],
    [
     9,
     "battle_s3_10811_1_2-01"
    ],
    [
     9,
     "battle_s3_10811_1_3-02"
    ],
    [
     17,
     "battle_s2_10811_1_1-02"
    ],
    [
     17,
     "battle_s2_10811_1_2-02"
    ],
    [
     17,
     "battle_s3_10811_1_0-02"
    ],
    [
     37,
     "battle_s3_10811_1_2-03"
    ]
   ]
  }
 ],
 "10812": [
  {
   "bundle": "666f5747ae2f0890aa8b2f49b02003504af287670804a98cdb6405e4e761bcc3",
   "name": "10812_Ishmael_JiashichunAppearance",
   "pair": [
    "85436c100246f90ecede0e94408f3022",
    "2cbaf824edde4c7b93e6fbbf9a9373ed"
   ],
   "voice": [
    [
     7,
     "battle_s2_10812_1_001-04"
    ],
    [
     7,
     "battle_s2_10812_1_002-04"
    ],
    [
     8,
     "battle_s2_10812_1_001-01"
    ],
    [
     8,
     "battle_s2_10812_1_001-03"
    ],
    [
     8,
     "battle_s2_10812_1_002"
    ],
    [
     8,
     "battle_s2_10812_1_002-01"
    ],
    [
     9,
     "battle_s3_10812_1_001"
    ],
    [
     9,
     "battle_s3_10812_1_003"
    ],
    [
     10,
     "battle_s2_10812_1_001-02"
    ],
    [
     10,
     "battle_s2_10812_1_001-04"
    ],
    [
     10,
     "battle_s2_10812_1_002"
    ],
    [
     10,
     "battle_s2_10812_1_002-03"
    ],
    [
     11,
     "battle_s3_10812_1_001"
    ],
    [
     11,
     "battle_s3_10812_1_003"
    ],
    [
     15,
     "battle_s2_10812_1_002-01"
    ],
    [
     16,
     "battle_s2_10812_1_001-01"
    ],
    [
     17,
     "battle_s2_10812_1_001-03"
    ],
    [
     17,
     "battle_s2_10812_1_001-04"
    ],
    [
     37,
     "battle_s2_10812_1_001"
    ],
    [
     37,
     "battle_s2_10812_1_001-03"
    ]
   ]
  }
 ],
 "10813": [
  {
   "bundle": "0b9b665b2160c5aea68d11c19460f3e3e52b5bd3e44eddcba4e62422d2200cdd",
   "name": "10813_Ishmael_HanafudaAppearance",
   "pair": [
    "20cde20abc7f7f4f36bb95360e3143aa",
    "ca25f19a3e652958ee4ba6f3ed7eabc6"
   ],
   "voice": [
    [
     7,
     "battle_s2_10813_1_1-01"
    ],
    [
     7,
     "battle_s2_10813_1_1-03"
    ],
    [
     8,
     "battle_s2_10813_1_1-02"
    ],
    [
     8,
     "battle_s2_10813_1_2-01"
    ],
    [
     8,
     "battle_s2_10813_1_3-04"
    ],
    [
     9,
     "battle_s2_10813_1_3-02"
    ],
    [
     9,
     "battle_s3_10813_1_1"
    ],
    [
     9,
     "battle_s3_10813_1_4"
    ],
    [
     10,
     "battle_special_10813_4"
    ],
    [
     10,
     "battle_special_10813_5"
    ],
    [
     10,
     "battle_special_10813_6"
    ],
    [
     10,
     "battle_special_10813_7"
    ],
    [
     11,
     "battle_s2_10813_1_3-03"
    ],
    [
     12,
     "battle_s2_10813_1_3"
    ],
    [
     12,
     "battle_special_10813_2"
    ],
    [
     13,
     "battle_special_10813_3"
    ],
    [
     13,
     "battle_special_10813_3-01"
    ],
    [
     16,
     "battle_special_10813_1"
    ],
    [
     17,
     "battle_s2_10813_1_1"
    ],
    [
     17,
     "battle_s2_10813_1_1-04"
    ],
    [
     17,
     "battle_s2_10813_1_2"
    ],
    [
     37,
     "battle_s2_10813_1_3-01"
    ],
    [
     37,
     "battle_s2_10813_1_3-04"
    ]
   ]
  }
 ],
 "10814": [
  {
   "bundle": "2aecf8419a30a3f41ae4aa09859c595496bd5ed8b92fdb571d14ac5488e6765a",
   "name": "10814_Ishmael_MiddleFinger_DiscipleAppearacne",
   "pair": [
    "42d2116eb66018ec744b86e38f761ede",
    "c41be6ee1844d0f66175e309c357c8ed"
   ],
   "voice": [
    [
     7,
     "battle_s1_10814_1_1"
    ],
    [
     7,
     "battle_s1_10814_1_1-01"
    ],
    [
     7,
     "battle_s1_10814_1_1-02"
    ],
    [
     7,
     "battle_s1_10814_1_1-04"
    ],
    [
     7,
     "battle_s1_10814_1_4-01"
    ],
    [
     8,
     "battle_s1_10814_1_1-04"
    ],
    [
     8,
     "battle_s1_10814_1_2-01"
    ],
    [
     8,
     "battle_s1_10814_1_3-01"
    ],
    [
     8,
     "battle_s2_10814_1_1"
    ],
    [
     8,
     "battle_s2_10814_1_4"
    ],
    [
     9,
     "battle_s1_10814_1_2-01"
    ],
    [
     9,
     "battle_s3_10814_1_1"
    ],
    [
     9,
     "battle_s3_10814_1_2"
    ],
    [
     10,
     "battle_s2_10814_1_1"
    ],
    [
     10,
     "battle_s2_10814_1_4-01"
    ],
    [
     11,
     "battle_s1_10814_1_2-01"
    ],
    [
     11,
     "battle_s3_10814_1_1"
    ],
    [
     11,
     "battle_s3_10814_1_2"
    ],
    [
     17,
     "battle_s1_10814_1_1"
    ],
    [
     17,
     "battle_s1_10814_1_1-02"
    ],
    [
     17,
     "battle_s1_10814_1_1-04"
    ],
    [
     37,
     "battle_s1_10814_1_1-05"
    ],
    [
     37,
     "battle_s1_10814_1_4-03"
    ]
   ]
  }
 ],
 "10815": [
  {
   "bundle": "881e47ff623a2c3107e7ab5627bae4a4c5d9201d2f8f614e42553ef11de40ede",
   "name": "10815_Ishmael_LCD_AengduAppearance",
   "pair": [
    "6804b4b059cbb95349d9380824cc0447",
    "1355aad3b3231469919543a832c35683"
   ],
   "voice": [
    [
     7,
     "battle_s2_10815_1_1-01"
    ],
    [
     7,
     "battle_s2_10815_1_1-05"
    ],
    [
     7,
     "battle_s2_10815_1_2-02"
    ],
    [
     7,
     "battle_s2_10815_1_3-04"
    ],
    [
     8,
     "battle_s2_10815_1_1-02"
    ],
    [
     8,
     "battle_s2_10815_1_2-01"
    ],
    [
     8,
     "battle_s2_10815_1_2-02"
    ],
    [
     8,
     "battle_s2_10815_1_2-05"
    ],
    [
     8,
     "battle_s2_10815_1_3-04"
    ],
    [
     9,
     "battle_s3_10815_1_1-01"
    ],
    [
     9,
     "battle_s3_10815_1_2-03"
    ],
    [
     9,
     "battle_s3_10815_1_4-01"
    ],
    [
     10,
     "battle_s2_10815_1_2-02"
    ],
    [
     10,
     "battle_special_10815_3_1"
    ],
    [
     10,
     "battle_special_10815_3_2"
    ],
    [
     11,
     "battle_s2_10815_1_3-04"
    ],
    [
     11,
     "battle_s3_10815_1_1-02"
    ],
    [
     11,
     "battle_s3_10815_1_2-02"
    ],
    [
     11,
     "battle_s3_10815_1_3-01"
    ],
    [
     11,
     "battle_s3_10815_1_4-03"
    ],
    [
     12,
     "battle_s2_10815_1_1-01"
    ],
    [
     12,
     "battle_s2_10815_1_1-03"
    ],
    [
     13,
     "battle_s2_10815_1_2-05"
    ],
    [
     13,
     "battle_s2_10815_1_3-03"
    ],
    [
     17,
     "battle_s2_10815_1_1-01"
    ],
    [
     17,
     "battle_s2_10815_1_2-01"
    ],
    [
     37,
     "battle_s2_10815_1_1-01"
    ],
    [
     37,
     "battle_s2_10815_1_1-03"
    ],
    [
     37,
     "battle_s2_10815_1_2-05"
    ],
    [
     37,
     "battle_s2_10815_1_3-03"
    ]
   ]
  }
 ],
 "10816": [
  {
   "bundle": "20993e1e151bcd6516b648b9e723941a938d3f325d786996ebd9bc3134021e09",
   "name": "10816_Ishmael_LeRouge_HighdomesticAppearance",
   "pair": [
    "8457ee31f461fd827d023707d90a3b0f",
    "957d78d84d61ada5d54777d1122a9660"
   ],
   "voice": [
    [
     7,
     "battle_s1_10816_1_1"
    ],
    [
     7,
     "battle_s1_10816_1_1-03"
    ],
    [
     8,
     "battle_s2_10816_1_1"
    ],
    [
     8,
     "battle_s2_10816_1_1-02"
    ],
    [
     9,
     "battle_s3_10816_1_1-02"
    ],
    [
     9,
     "battle_s3_10816_1_2-02"
    ],
    [
     9,
     "battle_s3_10816_1_3-02"
    ],
    [
     10,
     "battle_special_10816_3_1-01"
    ],
    [
     10,
     "battle_special_10816_3_1-02"
    ],
    [
     10,
     "battle_special_10816_3_2"
    ],
    [
     11,
     "battle_s3_10816_1_2-02"
    ],
    [
     11,
     "battle_s3_10816_1_3-01"
    ],
    [
     11,
     "battle_s3_10816_1_4-01"
    ],
    [
     11,
     "battle_special_10816_3_2-01"
    ],
    [
     12,
     "battle_s1_10816_1_2-03"
    ],
    [
     12,
     "battle_special_10816_3_2-04"
    ],
    [
     17,
     "battle_s3_10816_1_1"
    ],
    [
     17,
     "battle_special_10816_3_1-02"
    ],
    [
     17,
     "battle_special_10816_3_1-03"
    ],
    [
     37,
     "battle_s3_10816_1_1-02"
    ],
    [
     37,
     "battle_special_10816_3_1-04"
    ],
    [
     37,
     "battle_special_10816_3_2-03"
    ]
   ]
  }
 ],
 "10901": [
  {
   "bundle": "6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68",
   "name": "10901_Rodion_BaseAppearance",
   "pair": [
    "fa9117406893f0d812dc12b0955ed17c",
    "952bd30f48f4ff2ed9eea31e0f29b195"
   ],
   "voice": [
    [
     8,
     "battle_s2_10901_1"
    ],
    [
     9,
     "battle_s3_10901_1_1"
    ],
    [
     9,
     "battle_s3_10901_1_3"
    ],
    [
     9,
     "battle_s3_10901_1_4"
    ]
   ]
  }
 ],
 "10902": [
  {
   "bundle": "6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68",
   "name": "10902_Rodion_BlackCloudAppearance",
   "pair": [
    "fa9117406893f0d812dc12b0955ed17c",
    "952bd30f48f4ff2ed9eea31e0f29b195"
   ],
   "voice": [
    [
     8,
     "battle_s2_10902_1_1"
    ],
    [
     8,
     "battle_s2_10902_1_2"
    ],
    [
     9,
     "battle_s3_10902_1_1"
    ],
    [
     9,
     "battle_s3_10902_1_2"
    ]
   ]
  }
 ],
 "10903": [
  {
   "bundle": "6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68",
   "name": "10903_Rodion_EpiAppearance",
   "pair": [
    "fa9117406893f0d812dc12b0955ed17c",
    "952bd30f48f4ff2ed9eea31e0f29b195"
   ],
   "voice": [
    [
     8,
     "battle_s2_10903_1_1"
    ],
    [
     8,
     "battle_s2_10903_1_2"
    ],
    [
     9,
     "battle_s3_10903_1_1"
    ],
    [
     9,
     "battle_s3_10903_1_2"
    ]
   ]
  }
 ],
 "10904": [
  {
   "bundle": "6dea6d66bb0dc20fa5df133ad5fd46433f21b0058a377753e78c72e6541b5c68",
   "name": "10904_Rodion_NCorpAppearance",
   "pair": [
    "fa9117406893f0d812dc12b0955ed17c",
    "952bd30f48f4ff2ed9eea31e0f29b195"
   ],
   "voice": [
    [
     7,
     "battle_s2_10904_1_1"
    ],
    [
     8,
     "battle_s2_10904_1_1"
    ],
    [
     8,
     "battle_s2_10904_1_2"
    ],
    [
     9,
     "battle_s3_10904_1_1"
    ],
    [
     9,
     "battle_s3_10904_1_2"
    ],
    [
     9,
     "battle_s3_10904_1_3"
    ]
   ]
  }
 ],
 "10905": [
  {
   "bundle": "74bbc4b3c0f9ecf3fecb1ae575f14e43cfe108bac18cbf8390f4733c7f9bb900",
   "name": "10905_Rodion_EliteFixerAppearance",
   "pair": [
    "1e64c6359f1ac2fa4650e5367dca112f",
    "8590c4fc3e15342e35ed6c99971caaab"
   ],
   "voice": [
    [
     8,
     "battle_s2_10905_1_1"
    ],
    [
     8,
     "battle_s2_10905_1_2"
    ],
    [
     8,
     "battle_s2_10905_1_3"
    ],
    [
     9,
     "battle_s3_10905_1_1"
    ],
    [
     9,
     "battle_s3_10905_1_2"
    ],
    [
     9,
     "battle_s3_10905_1_3"
    ]
   ]
  }
 ],
 "10906": [
  {
   "bundle": "9947da20eb7cfb27ee30a65a0d0b88449aabde6a68956f80387ee23cb383839a",
   "name": "10906_Rodion_ZweiAppearance",
   "pair": [
    "10d5d1ea310ba76fc8ae0addd9ee2565",
    "93b11397af785069d3bfb051a4c1e3d8"
   ],
   "voice": [
    [
     7,
     "battle_s2_10906_1_1-01"
    ],
    [
     7,
     "battle_s2_10906_1_2"
    ],
    [
     8,
     "battle_s2_10906_1_1"
    ],
    [
     8,
     "battle_s2_10906_1_3"
    ],
    [
     9,
     "battle_s3_10906_1_1-01"
    ],
    [
     9,
     "battle_s3_10906_1_2-01"
    ],
    [
     9,
     "battle_s3_10906_1_3"
    ]
   ]
  }
 ],
 "10907": [
  {
   "bundle": "7dce8c827d7c20847f6ab96d5c14b63cca0cc76999742a4439c384452e29688e",
   "name": "10907_Rodion_DieciAppearance",
   "pair": [
    "1b77079d9fe5e5a66f7b28976b3e13e1",
    "4b025026719d8949515622a3d433937a"
   ],
   "voice": [
    [
     7,
     "battle_s2_10907_1_1-01"
    ],
    [
     7,
     "battle_s2_10907_1_3"
    ],
    [
     8,
     "battle_s2_10907_1_1-02"
    ],
    [
     8,
     "battle_s2_10907_1_2"
    ],
    [
     8,
     "battle_s2_10907_1_3-01"
    ],
    [
     9,
     "battle_s2_10907_1_1"
    ],
    [
     9,
     "battle_s2_10907_1_1-01"
    ],
    [
     9,
     "battle_s2_10907_1_2-01"
    ],
    [
     9,
     "battle_s3_10907_1_1"
    ]
   ]
  }
 ],
 "10908": [
  {
   "bundle": "0555a615e0ecb15d6ad708c45ff29b50dfd6cbbb64f779b89ce352cdd144f7c2",
   "name": "10908_Rodion_LiuAppearance",
   "pair": [
    "cc3c384225b19be637f44f718140de7a",
    "15a2a7ddfe3a956e7e8f8551ff0c0ad2"
   ],
   "voice": [
    [
     7,
     "battle_s2_10908_1_3"
    ],
    [
     7,
     "battle_s2_10908_1_3_1"
    ],
    [
     8,
     "battle_s2_10908_1_1-04"
    ],
    [
     8,
     "battle_s2_10908_1_1-05"
    ],
    [
     8,
     "battle_s2_10908_1_2_1"
    ],
    [
     9,
     "battle_s2_10908_1_1-01"
    ],
    [
     9,
     "battle_s2_10908_1_2_1-03"
    ],
    [
     9,
     "battle_s2_10908_1_2_2-02"
    ],
    [
     9,
     "battle_s3_10908_1_1"
    ],
    [
     9,
     "battle_s3_10908_1_2"
    ],
    [
     10,
     "battle_s2_10908_1_1-05"
    ],
    [
     17,
     "battle_s2_10908_1_1-03"
    ],
    [
     17,
     "battle_s2_10908_1_1-06"
    ]
   ]
  }
 ],
 "10909": [
  {
   "bundle": "7acc803ea418a19c5b64b9256e3f0e28e704e3c19a396d4ddafde4a6ead4a53c",
   "name": "10909_Rodion_TCorpAppearance",
   "pair": [
    "6eca4d57ed8db0e4ce435bba545c7ca9",
    "cd72c5b8678ea64e9bc0819a02906b5e"
   ],
   "voice": [
    [
     7,
     "battle_s2_10909_1_4-01"
    ],
    [
     7,
     "battle_s3_10909_1_1"
    ],
    [
     8,
     "battle_s2_10909_1_1-01"
    ],
    [
     8,
     "battle_s2_10909_1_6"
    ],
    [
     8,
     "battle_s3_10909_1_3-02"
    ],
    [
     9,
     "battle_s2_10909_1_3-01"
    ],
    [
     9,
     "battle_s2_10909_1_5"
    ],
    [
     9,
     "battle_s3_10909_1_2"
    ],
    [
     9,
     "battle_s3_10909_1_2-02"
    ],
    [
     17,
     "battle_s2_10909_1_4-01"
    ],
    [
     17,
     "battle_s2_10909_1_5-01"
    ]
   ]
  }
 ],
 "10910": [
  {
   "bundle": "6a339be8fc857d3c9e097a183eb1e78eb4aebc3db438fbfe46d5ab03fda0a844",
   "name": "10910_Rodion_DevyatAppearance",
   "pair": [
    "d3c6bac2799e5815be020f931111cd20",
    "e801f2d437fcc4b16874aa30129513ea"
   ],
   "voice": [
    [
     7,
     "battle_s2_10910_1_1"
    ],
    [
     7,
     "battle_s2_10910_1_2_1"
    ],
    [
     8,
     "battle_s2_10910_1_2_1-01"
    ],
    [
     8,
     "battle_s2_10910_1_2_2-03"
    ],
    [
     9,
     "battle_s2_10910_1_2_1-03"
    ],
    [
     9,
     "battle_s3_10910_1_1-01"
    ],
    [
     10,
     "battle_s3_10910_1_1-02"
    ],
    [
     17,
     "battle_s2_10910_1_2_1-05"
    ],
    [
     17,
     "battle_s2_10910_1_2_2-01"
    ],
    [
     17,
     "battle_s2_10910_1_2_2-04"
    ]
   ]
  }
 ],
 "10911": [
  {
   "bundle": "d791875dbdb451e13555183e22f9e1b507699f951b6ef94bfd6546478b5f132b",
   "name": "10911_Rodion_DulcineaAppearance",
   "pair": [
    "1a326914526208e5a5a6592dfb37e172",
    "8234257685c35b5de1031afed32549bb"
   ],
   "voice": [
    [
     7,
     "battle_s2_10911_1_2-04"
    ],
    [
     7,
     "battle_s3_10911_1_1-02"
    ],
    [
     8,
     "battle_s2_10911_1_1-03"
    ],
    [
     8,
     "battle_s2_10911_1_2"
    ],
    [
     8,
     "battle_s2_10911_1_2-03"
    ],
    [
     9,
     "battle_s3_10911_1_1"
    ],
    [
     9,
     "battle_s3_10911_1_2"
    ],
    [
     9,
     "battle_s3_10911_1_2-03"
    ],
    [
     9,
     "battle_s3_10911_1_3"
    ],
    [
     9,
     "battle_s3_10911_1_4"
    ],
    [
     9,
     "battle_s3_10911_1_5"
    ],
    [
     10,
     "battle_s3_10911_1_4-03"
    ],
    [
     10,
     "battle_s3_10911_1_5"
    ],
    [
     10,
     "battle_s3_10911_1_5-03"
    ],
    [
     10,
     "battle_s3_10911_1_6"
    ],
    [
     15,
     "battle_s3_10911_1_5-02"
    ],
    [
     17,
     "battle_s2_10911_1_1-02"
    ],
    [
     17,
     "battle_s3_10911_1_1-02"
    ],
    [
     17,
     "battle_s3_10911_1_2"
    ],
    [
     37,
     "battle_s2_10911_1_1-04"
    ],
    [
     37,
     "battle_s2_10911_1_2"
    ]
   ]
  }
 ],
 "10912": [
  {
   "bundle": "47692480445f282d9f4ce5612355f0e5c276e3054157271ed68d06c74ef456d1",
   "name": "10912_Rodion_Heishou_SiAppearance",
   "pair": [
    "917a518bc129ff577d11edb59bfdfda5",
    "1aebd73890bc5f0b56e81b41b939266e"
   ],
   "voice": [
    [
     7,
     "battle_s3_10912_1_1"
    ],
    [
     7,
     "battle_s3_10912_1_2-02"
    ],
    [
     8,
     "battle_s2_10912_1_2"
    ],
    [
     8,
     "battle_s3_10912_1_2"
    ],
    [
     8,
     "battle_s3_10912_1_2-03"
    ],
    [
     9,
     "battle_s3_10912_1_1-01"
    ],
    [
     9,
     "battle_s3_10912_1_3"
    ],
    [
     17,
     "battle_s3_10912_1_1"
    ],
    [
     17,
     "battle_s3_10912_1_1-01"
    ],
    [
     17,
     "battle_s3_10912_1_2"
    ],
    [
     37,
     "battle_s3_10912_1_1"
    ],
    [
     37,
     "battle_s3_10912_1_2"
    ]
   ]
  }
 ],
 "10913": [
  {
   "bundle": "dcbcf7b9f95b7b4f162a8c2b961918edb8cba724c8000a75d82709f7463c1946",
   "name": "10913_Rodion_KnightOfDespairAppearance",
   "pair": [
    "7fa199efaafc6610317dfa0b26d1f99e",
    "bdcc30414aa2890d4e2fbb866a8bdbda"
   ],
   "voice": [
    [
     7,
     "battle_s2_10913_1_2"
    ],
    [
     7,
     "battle_s2_10913_1_2-03"
    ],
    [
     8,
     "battle_s2_10913_1_1"
    ],
    [
     8,
     "battle_s2_10913_1_2-01"
    ],
    [
     8,
     "battle_s2_10913_1_2-04"
    ],
    [
     9,
     "battle_s2_10913_1_3"
    ],
    [
     9,
     "battle_s3_10913_1_1"
    ],
    [
     9,
     "battle_s3_10913_1_3"
    ],
    [
     11,
     "battle_s2_10913_1_2-02"
    ],
    [
     11,
     "battle_s2_10913_1_2-04"
    ],
    [
     12,
     "battle_s2_10913_1_1-01"
    ],
    [
     12,
     "battle_s2_10913_1_2-02"
    ],
    [
     12,
     "battle_s2_10913_1_3-02"
    ],
    [
     12,
     "battle_s3_10913_1_2"
    ],
    [
     13,
     "battle_s2_10913_1_3-02"
    ],
    [
     13,
     "battle_s3_10913_1_1"
    ],
    [
     13,
     "battle_s3_10913_1_3"
    ],
    [
     16,
     "battle_s2_10913_1_2-02"
    ],
    [
     17,
     "battle_s2_10913_1_2"
    ],
    [
     17,
     "battle_s2_10913_1_2-03"
    ],
    [
     17,
     "battle_s2_10913_1_2-04"
    ],
    [
     37,
     "battle_s2_10913_1_2-03"
    ],
    [
     37,
     "battle_s2_10913_1_3-02"
    ],
    [
     37,
     "battle_s2_10913_1_3-03"
    ]
   ]
  }
 ],
 "10914": [
  {
   "bundle": "ea1c697c46b891062ae5a5a3ad513771bcb00f9a0ba5b945f97ac2da968047e5",
   "name": "10914_Rodion_RCorpAppearance",
   "pair": [
    "d2ba2f94ece14e7ddd83ceb7d5664685",
    "d179012fc6f036fd721ad4dea724d300"
   ],
   "voice": [
    [
     7,
     "battle_s2_10914_1_1-02"
    ],
    [
     7,
     "battle_s3_10914_1_1-02"
    ],
    [
     7,
     "battle_s3_10914_1_3-02"
    ],
    [
     8,
     "battle_s2_10914_1_1-01"
    ],
    [
     8,
     "battle_s2_10914_1_2"
    ],
    [
     8,
     "battle_s3_10914_1_1"
    ],
    [
     9,
     "battle_s3_10914_1_1-01"
    ],
    [
     9,
     "battle_s3_10914_1_2"
    ],
    [
     9,
     "battle_s3_10914_1_3"
    ],
    [
     9,
     "battle_s3_10914_1_3-02"
    ],
    [
     9,
     "battle_s3_10914_1_4"
    ],
    [
     17,
     "battle_s2_10914_1_1-02"
    ],
    [
     17,
     "battle_s3_10914_1_3-01"
    ]
   ]
  }
 ],
 "10915": [
  {
   "bundle": "06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c",
   "name": "10915_Rodion_RingFinger_FauvismeDocentAppearance",
   "pair": [
    "93c723fafcd45ed7ad0d5c05b8505506",
    "2134831f1e20201e88f3bcab02b08517"
   ],
   "voice": [
    [
     7,
     "battle_s2_10915_1_1"
    ],
    [
     7,
     "battle_s2_10915_1_1-02"
    ],
    [
     8,
     "battle_s2_10915_1_1-03"
    ],
    [
     8,
     "battle_s2_10915_1_2-03"
    ],
    [
     9,
     "battle_s3_10915_1_1"
    ],
    [
     9,
     "battle_s3_10915_1_2"
    ],
    [
     9,
     "battle_s3_10915_1_3-01"
    ],
    [
     9,
     "battle_s3_10915_1_5"
    ],
    [
     10,
     "battle_special_10915_2_3"
    ],
    [
     11,
     "battle_s2_10915_1_1-01"
    ],
    [
     11,
     "battle_s2_10915_1_2-01"
    ],
    [
     12,
     "battle_s3_10915_1_2-02"
    ],
    [
     12,
     "battle_s3_10915_1_4"
    ],
    [
     12,
     "battle_s3_10915_1_4-01"
    ],
    [
     12,
     "battle_special_10915_1_1"
    ],
    [
     12,
     "battle_special_10915_1_3"
    ],
    [
     17,
     "battle_s2_10915_1_2-01"
    ],
    [
     17,
     "battle_s3_10915_1_2-03"
    ],
    [
     17,
     "battle_s3_10915_1_3-03"
    ],
    [
     37,
     "battle_s2_10915_1_2-04"
    ]
   ]
  },
  {
   "bundle": "06bb764120d80f02c83fc9a51651fecfc480e6524ee6ebeda04f953f3df46a5c",
   "name": "10915_Rodion_RingFinger_FauvismeDocent_MaskAppearance",
   "pair": [
    "93c723fafcd45ed7ad0d5c05b8505506",
    "2134831f1e20201e88f3bcab02b08517"
   ],
   "voice": [
    [
     7,
     "battle_s2_10915_1_1-04"
    ],
    [
     7,
     "battle_s2_10915_1_2-05"
    ],
    [
     8,
     "battle_s2_10915_1_1-06"
    ],
    [
     8,
     "battle_s2_10915_1_2-03"
    ],
    [
     9,
     "battle_s2_10915_1_2-06"
    ],
    [
     9,
     "battle_s3_10915_1_1"
    ],
    [
     9,
     "battle_s3_10915_1_2"
    ],
    [
     9,
     "battle_s3_10915_1_5"
    ],
    [
     11,
     "battle_s3_10915_1_3-01"
    ],
    [
     11,
     "battle_s3_10915_1_4-03"
    ],
    [
     12,
     "battle_s3_10915_1_4-02"
    ],
    [
     12,
     "battle_special_10915_1_1"
    ],
    [
     12,
     "battle_special_10915_1_2"
    ],
    [
     12,
     "battle_special_10915_1_3"
    ],
    [
     17,
     "battle_s2_10915_1_2-01"
    ],
    [
     17,
     "battle_s3_10915_1_2-03"
    ],
    [
     17,
     "battle_s3_10915_1_3-03"
    ],
    [
     37,
     "battle_s2_10915_1_2-04"
    ]
   ]
  }
 ],
 "10916": [
  {
   "bundle": "117655498f37c8f8ad007cc6c6124cd310b0a7e7383c73d860165fb430ce070f",
   "name": "10916_Rodion_Thumb_FatherAppearance",
   "pair": [
    "977b949a63c3203388cc1143c4c226ab",
    "272def915b97e59677d3ae4de6a81b79"
   ],
   "voice": [
    [
     7,
     "battle_s2_10916_1_2-04"
    ],
    [
     8,
     "battle_s2_10916_1_1-05"
    ],
    [
     8,
     "battle_s2_10916_1_2-07"
    ],
    [
     8,
     "battle_s2_10916_1_3"
    ],
    [
     9,
     "battle_s2_10916_1_1-06"
    ],
    [
     9,
     "battle_s3_10916_1_1"
    ],
    [
     9,
     "battle_s3_10916_1_1-01"
    ],
    [
     9,
     "battle_s3_10916_1_1-02"
    ],
    [
     10,
     "battle_s2_10916_1_1-08"
    ],
    [
     10,
     "battle_s2_10916_1_2-05"
    ],
    [
     11,
     "battle_special_10916_3"
    ],
    [
     12,
     "battle_s2_10916_1_1-04"
    ],
    [
     12,
     "battle_s2_10916_1_2-08"
    ],
    [
     12,
     "battle_special_10916_4"
    ],
    [
     13,
     "battle_special_10916_5_2"
    ],
    [
     17,
     "battle_s2_10916_1_1"
    ],
    [
     17,
     "battle_s2_10916_1_1-01"
    ],
    [
     17,
     "battle_s2_10916_1_1-02"
    ],
    [
     17,
     "battle_s2_10916_1_2-01"
    ],
    [
     17,
     "battle_s2_10916_1_2-03"
    ],
    [
     20,
     "battle_special_10916_7"
    ],
    [
     37,
     "battle_s2_10916_1_1-03"
    ],
    [
     37,
     "battle_s2_10916_1_2-02"
    ],
    [
     37,
     "battle_s2_10916_1_2-06"
    ]
   ]
  }
 ],
 "10917": [
  {
   "bundle": "6772cf28bf61808889c0c23a6f13454b4f6e388950d06f1fd15c6d3f604b9ae1",
   "name": "10917_Rodion_ScissorsAppearance",
   "pair": [
    "7a1078d78aa0ff8cf7d286e67a20c842",
    "6193922e2ce958dd99896a47c23641aa"
   ],
   "voice": [
    [
     7,
     "battle_special_10917_1"
    ],
    [
     8,
     "battle_s2_10917_1_1"
    ],
    [
     8,
     "battle_s2_10917_1_2"
    ],
    [
     8,
     "battle_s3_10917_1_a_2"
    ],
    [
     9,
     "battle_s3_10917_1_b_1"
    ],
    [
     9,
     "battle_s3_10917_1_b_2"
    ],
    [
     9,
     "battle_s3_10917_1_b_3"
    ],
    [
     10,
     "battle_special_10917_4_a"
    ],
    [
     10,
     "battle_special_10917_4_c"
    ],
    [
     11,
     "battle_s2_10917_1_1"
    ],
    [
     11,
     "battle_special_10917_2"
    ],
    [
     12,
     "battle_s3_10917_1_a_2-05"
    ],
    [
     17,
     "battle_s3_10917_1_a_2-01"
    ],
    [
     17,
     "battle_s3_10917_1_a_2-02"
    ],
    [
     17,
     "battle_s3_10917_1_a_2-07"
    ],
    [
     20,
     "battle_s3_10917_1_a_2-01"
    ],
    [
     37,
     "battle_s3_10917_1_a_2-06"
    ],
    [
     37,
     "battle_s3_10917_1_a_2-08"
    ]
   ]
  }
 ],
 "11001": [
  {
   "bundle": "20a13308883e7bf8a6f0b4f12ffec557058f4a132740572a824e239dba02bcf2",
   "name": "11001_Sinclair_BaseAppearance",
   "pair": [
    "f58019fa13dc13b0154b3fb970aa2f3b",
    "9a795d6769ffeb078ea29ee8d9a3b9db"
   ],
   "voice": [
    [
     8,
     "battle_s2_11001_1_1"
    ],
    [
     8,
     "battle_s2_11001_1_2"
    ],
    [
     9,
     "battle_s3_11001_1_2"
    ],
    [
     9,
     "battle_s3_11001_1_3"
    ]
   ]
  }
 ],
 "11002": [
  {
   "bundle": "20a13308883e7bf8a6f0b4f12ffec557058f4a132740572a824e239dba02bcf2",
   "name": "11002_Sinclair_SwordGroupAppearance",
   "pair": [
    "f58019fa13dc13b0154b3fb970aa2f3b",
    "9a795d6769ffeb078ea29ee8d9a3b9db"
   ],
   "voice": [
    [
     8,
     "battle_s2_11002_1_1"
    ],
    [
     8,
     "battle_s2_11002_1_2"
    ],
    [
     8,
     "battle_s2_11002_1_3"
    ],
    [
     9,
     "battle_s3_11002_1_1"
    ],
    [
     9,
     "battle_s3_11002_1_2"
    ]
   ]
  }
 ],
 "11003": [
  {
   "bundle": "20a13308883e7bf8a6f0b4f12ffec557058f4a132740572a824e239dba02bcf2",
   "name": "11003_Sinclair_ZweiAppearance",
   "pair": [
    "f58019fa13dc13b0154b3fb970aa2f3b",
    "9a795d6769ffeb078ea29ee8d9a3b9db"
   ],
   "voice": [
    [
     8,
     "battle_s2_11003_1_1"
    ],
    [
     8,
     "battle_s2_11003_1_2"
    ],
    [
     9,
     "battle_s3_11003_1_1"
    ],
    [
     9,
     "battle_s3_11003_1_2"
    ]
   ]
  }
 ],
 "11004": [
  {
   "bundle": "20a13308883e7bf8a6f0b4f12ffec557058f4a132740572a824e239dba02bcf2",
   "name": "11004_Sinclair_MexicanAppearance",
   "pair": [
    "f58019fa13dc13b0154b3fb970aa2f3b",
    "9a795d6769ffeb078ea29ee8d9a3b9db"
   ],
   "voice": [
    [
     8,
     "battle_s2_11004_1_1"
    ],
    [
     8,
     "battle_s2_11004_1_2"
    ],
    [
     8,
     "battle_s2_11004_1_3"
    ],
    [
     8,
     "battle_s2_11004_1_4"
    ],
    [
     9,
     "battle_s3_11004_1"
    ]
   ]
  }
 ],
 "11005": [
  {
   "bundle": "cbf12bb4dc5a00c600c3e63cc640405cfb07e98ed217f0eaa89e4c3a9f0c1c1d",
   "name": "11005_Sinclair_NCorpAppearance",
   "pair": [
    "bffb31050584a47fd9e65ca4363bf8eb",
    "1c4fc4380d424ef30983142869abddb3"
   ],
   "voice": [
    [
     7,
     "battle_s1_11005_1"
    ],
    [
     8,
     "battle_s2_11005_1_1"
    ],
    [
     8,
     "battle_s2_11005_1_2"
    ],
    [
     8,
     "battle_s2_11005_1_3"
    ],
    [
     8,
     "battle_s2_11005_1_4"
    ],
    [
     9,
     "battle_s3_11005_1_1"
    ],
    [
     9,
     "battle_s3_11005_1_2"
    ]
   ]
  }
 ],
 "11006": [
  {
   "bundle": "e36ec37f6bceb847a5d7a2621060c591faffa61e48f706c41f99801a850b45ef",
   "name": "11006_Sinclair_TalismanAppearance",
   "pair": [
    "fa37efa422a080d6dcb8b489643b73ba",
    "98725e9ed535f5958a06f9c8869a2fec"
   ],
   "voice": [
    [
     8,
     "battle_s2_11006_1_1"
    ],
    [
     8,
     "battle_s2_11006_1_2"
    ],
    [
     8,
     "battle_s2_11006_1_2-02"
    ],
    [
     9,
     "battle_s3_11006_1_1"
    ],
    [
     9,
     "battle_s3_11006_1_2-03"
    ]
   ]
  }
 ],
 "11007": [
  {
   "bundle": "06d1d25b2a361262024ef49cc1a519ae7de4055960fe2dfd31893eebcd41388b",
   "name": "11007_Sinclair_WorkshopWorkerAppearance",
   "pair": [
    "4658b362b8db11a8276605dcf0512afb",
    "9d440aa6e83e7f1d614b4026c75d2455"
   ],
   "voice": [
    [
     7,
     "battle_s2_11007_1-01"
    ],
    [
     7,
     "battle_s3_11007_1_1-01"
    ],
    [
     8,
     "battle_s2_11007_1"
    ],
    [
     9,
     "battle_s3_11007_1_1"
    ],
    [
     9,
     "battle_s3_11007_1_2"
    ]
   ]
  }
 ],
 "11008": [
  {
   "bundle": "197f23ae4dd5f1db442dc954bb9f269d0a2d0ecaf931bb2518732bfe490e909a",
   "name": "11008_Sinclair_CinqAppearance",
   "pair": [
    "cf420cc9175bf08a9997679c5b2a81bd",
    "3f1f4452b18a144654b6cf7f1139e59d"
   ],
   "voice": [
    [
     7,
     "battle_s2_11008_1_2-02"
    ],
    [
     8,
     "battle_s2_11008_1_3-04"
    ],
    [
     9,
     "battle_s2_11008_1_1-04"
    ],
    [
     9,
     "battle_s2_11008_1_2-04"
    ],
    [
     9,
     "battle_s3_11008_1-02"
    ],
    [
     17,
     "battle_s2_11008_1_1"
    ]
   ]
  }
 ],
 "11009": [
  {
   "bundle": "083938e3c9ced0c284b388f93fb5a0be56cf4c80a55aeb86f0afb7e19f743100",
   "name": "11009_Sinclair_PhilipAppearance",
   "pair": [
    "8a58254572d83d9e21a8458bba0b166f",
    "16937fc73f3d692892eb73654eb70ca5"
   ],
   "voice": [
    [
     7,
     "battle_s2_11009_1_1"
    ],
    [
     8,
     "battle_s2_11009_1_1-01"
    ],
    [
     8,
     "battle_s2_11009_1_2"
    ],
    [
     8,
     "battle_s2_11009_1_3-01"
    ],
    [
     9,
     "battle_s2_11009_2_2-02"
    ],
    [
     9,
     "battle_s3_11009_1_1"
    ],
    [
     9,
     "battle_s3_11009_1_2"
    ],
    [
     17,
     "battle_s2_11009_1_2-01"
    ]
   ]
  },
  {
   "bundle": "083938e3c9ced0c284b388f93fb5a0be56cf4c80a55aeb86f0afb7e19f743100",
   "name": "11009_Sinclair_Philip_AwakenAppearance",
   "pair": [
    "8a58254572d83d9e21a8458bba0b166f",
    "16937fc73f3d692892eb73654eb70ca5"
   ],
   "voice": [
    [
     7,
     "battle_s2_11009_2_2-02"
    ],
    [
     8,
     "battle_s2_11009_2_2"
    ],
    [
     8,
     "battle_s2_11009_2_3"
    ],
    [
     8,
     "battle_s2_11009_2_3-03"
    ],
    [
     8,
     "battle_s2_11009_2_4"
    ],
    [
     9,
     "battle_s3_11009_2_1"
    ],
    [
     17,
     "battle_s2_11009_2_1-02"
    ],
    [
     17,
     "battle_s2_11009_2_3-01"
    ]
   ]
  }
 ],
 "11010": [
  {
   "bundle": "bb711c1263b12839a53a3ea73545cee550e8ecd3fa03a10388f272006792652e",
   "name": "11010_Sinclair_Zwei_WestAppearance",
   "pair": [
    "dd4a2aecbed82992fff1e1ec251a5444",
    "6324176f6569d2d30577eb9fe79d2c9c"
   ],
   "voice": [
    [
     7,
     "battle_s2_11010_1_2"
    ],
    [
     7,
     "battle_s2_11010_1_2-01"
    ],
    [
     8,
     "battle_s2_11010_1_2-03"
    ],
    [
     8,
     "battle_s3_11010_1_3-03"
    ],
    [
     9,
     "battle_s3_11010_1_2-02"
    ],
    [
     9,
     "battle_s3_11010_1_3-01"
    ],
    [
     9,
     "battle_s3_11010_1_3-02"
    ],
    [
     17,
     "battle_s2_11010_1_1-02"
    ],
    [
     17,
     "battle_s2_11010_1_1-03"
    ],
    [
     17,
     "battle_s3_11010_1_2-04"
    ],
    [
     23,
     "battle_s2_11010_1_1-01"
    ],
    [
     37,
     "battle_s4_11010_3-02"
    ]
   ]
  }
 ],
 "11011": [
  {
   "bundle": "03eb7b72c14e8560c99528a68ab9699bcd66379b44555b9981e3439f14e26a67",
   "name": "11011_Sinclair_DevyatAppearance",
   "pair": [
    "408129f3ead0b6a8d12be8dcaa539f73",
    "ae20570484350f5b8f476ec99c021735"
   ],
   "voice": [
    [
     7,
     "battle_s2_11011_1_1"
    ],
    [
     7,
     "battle_s2_11011_1_2"
    ],
    [
     8,
     "battle_s2_11011_1_1-03"
    ],
    [
     8,
     "battle_s2_11011_1_2-02"
    ],
    [
     8,
     "battle_s2_11011_1_3-02"
    ],
    [
     9,
     "battle_s3_11011_1_1-02"
    ],
    [
     9,
     "battle_s3_11011_1_2-03"
    ],
    [
     9,
     "battle_s3_11011_1_3"
    ],
    [
     9,
     "battle_s3_11011_1_3-02"
    ],
    [
     9,
     "battle_s3_11011_1_4-01"
    ],
    [
     9,
     "battle_s3_11011_1_4-02"
    ],
    [
     10,
     "battle_s2_11011_1_3-03"
    ],
    [
     10,
     "battle_s3_11011_1_1-02"
    ],
    [
     17,
     "battle_s2_11011_1_1-02"
    ],
    [
     17,
     "battle_s2_11011_1_2-03"
    ],
    [
     17,
     "battle_s3_11011_1_1-01"
    ]
   ]
  }
 ],
 "11012": [
  {
   "bundle": "72e3335969a9a66633e0bdabe2bdada624f2382fb83ccbd82e6d8a5cf9262f98",
   "name": "11012_Sinclair_MiddleAppearance",
   "pair": [
    "084ed187b6c837463d2af362b8b6bfce",
    "370f71e5cb21bb7db6fb6beefbdc857a"
   ],
   "voice": [
    [
     7,
     "battle_s2_11012_1_1"
    ],
    [
     7,
     "battle_s2_11012_1_1-02"
    ],
    [
     8,
     "battle_s2_11012_1_2"
    ],
    [
     8,
     "battle_s2_11012_1_2-01"
    ],
    [
     8,
     "battle_s2_11012_1_2-02"
    ],
    [
     9,
     "battle_s3_11012_1_1-02"
    ],
    [
     9,
     "battle_s3_11012_1_2-01"
    ],
    [
     9,
     "battle_s3_11012_1_2-02"
    ],
    [
     9,
     "battle_s3_11012_1_3-02"
    ],
    [
     10,
     "battle_s2_11012_1_1-04"
    ],
    [
     10,
     "battle_s2_11012_1_2-04"
    ],
    [
     17,
     "battle_s2_11012_1_2-03"
    ],
    [
     17,
     "battle_s3_11012_1_1"
    ],
    [
     17,
     "battle_s3_11012_1_1-01"
    ]
   ]
  }
 ],
 "11013": [
  {
   "bundle": "3226b4add66501d22da20fb137a75d59593427cfc34c8432a6ad46b7ff33fbf4",
   "name": "11013_Sinclair_Thumb_SoldatoAppearance",
   "pair": [
    "5deb2bd5f6e54a66979c0c73da92d5a1",
    "669ab742220062055d44dae160aba052"
   ],
   "voice": [
    [
     7,
     "battle_s2_11013_1_1-01"
    ],
    [
     7,
     "battle_s2_11013_1_2-03"
    ],
    [
     8,
     "battle_s2_11013_1_1-02"
    ],
    [
     8,
     "battle_s2_11013_1_2-02"
    ],
    [
     9,
     "battle_s2_11013_1_1"
    ],
    [
     9,
     "battle_s3_11013_1_2-01"
    ],
    [
     9,
     "battle_s3_11013_1_3"
    ],
    [
     9,
     "battle_s3_11013_1_4-01"
    ],
    [
     17,
     "battle_s2_11013_1_1-03"
    ],
    [
     17,
     "battle_s2_11013_1_1-04"
    ],
    [
     17,
     "battle_s2_11013_1_2"
    ]
   ]
  }
 ],
 "11014": [
  {
   "bundle": "20bb1c6572a808d6c906d54cce1dfa6758eadd07c3d8ba652e8aa263bdf793d0",
   "name": "11014_Sinclair_Heishou_YouAppearance",
   "pair": [
    "56d44be000eb7e618aea036d41e63327",
    "23080850f7a7cf04ec48958703d0f270"
   ],
   "voice": [
    [
     7,
     "battle_s2_11014_1_1"
    ],
    [
     7,
     "battle_s2_11014_1_1-02"
    ],
    [
     8,
     "battle_s2_11014_1_1"
    ],
    [
     8,
     "battle_s2_11014_1_1-01"
    ],
    [
     8,
     "battle_s2_11014_1_2-02"
    ],
    [
     9,
     "battle_s2_11014_1_2-03"
    ],
    [
     9,
     "battle_s3_11014_1_3"
    ],
    [
     9,
     "battle_s3_11014_1_5"
    ],
    [
     9,
     "battle_s3_11014_1_6-02"
    ],
    [
     9,
     "battle_s3_11014_1_7-01"
    ],
    [
     10,
     "battle_s2_11014_1_2"
    ],
    [
     10,
     "battle_s3_11014_1_4-01"
    ],
    [
     17,
     "battle_s2_11014_1_1"
    ],
    [
     17,
     "battle_s2_11014_1_1-03"
    ],
    [
     37,
     "battle_s2_11014_1_2-01"
    ]
   ]
  }
 ],
 "11015": [
  {
   "bundle": "85be75ef4edb04ffa28f287fb1642be8426bb7adf6c3e96facf41602b7d38c57",
   "name": "11015_Sinclair_PinkyFinger_DiscipleAppearance",
   "pair": [
    "180325819a1d965e9974b248ebc106fe",
    "757c1e8d255af6d25bb86104b2cfdbb9"
   ],
   "voice": [
    [
     7,
     "battle_s2_11015_1_1-01"
    ],
    [
     7,
     "battle_s2_11015_1_2"
    ],
    [
     8,
     "battle_s2_11015_1_4"
    ],
    [
     8,
     "battle_s2_11015_1_5"
    ],
    [
     8,
     "battle_s2_11015_1_6-01"
    ],
    [
     8,
     "battle_s2_11015_1_7"
    ],
    [
     9,
     "battle_s3_11015_1_5"
    ],
    [
     9,
     "battle_s3_11015_1_6"
    ],
    [
     9,
     "battle_s3_11015_1_7"
    ],
    [
     17,
     "battle_s2_11015_1_1-02"
    ],
    [
     17,
     "battle_s2_11015_1_3-03"
    ],
    [
     17,
     "battle_s3_11015_1_2-02"
    ],
    [
     37,
     "battle_s2_11015_1_1-03"
    ],
    [
     37,
     "battle_s2_11015_1_3-01"
    ]
   ]
  }
 ],
 "11016": [
  {
   "bundle": "383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640",
   "name": "11016_Sinclair_BuffetAppearance",
   "pair": [
    "7191c41e66e73770717fcfaa6b0a01fe",
    "f2ca658dcb4d1520a65257441f80672c"
   ],
   "voice": [
    [
     7,
     "battle_s1_11016_1_2-05"
    ],
    [
     7,
     "battle_special_11016_1_a"
    ],
    [
     7,
     "battle_special_11016_1_b"
    ],
    [
     8,
     "battle_s2_11016_1_1-05"
    ],
    [
     8,
     "battle_s2_11016_1_b"
    ],
    [
     9,
     "battle_s3_11016_1_1"
    ],
    [
     9,
     "battle_s3_11016_1_2"
    ],
    [
     9,
     "battle_s3_11016_1_3"
    ],
    [
     10,
     "battle_s1_11016_1_2-03"
    ],
    [
     10,
     "battle_special_11016_2_a"
    ],
    [
     10,
     "battle_special_11016_2_b"
    ],
    [
     11,
     "battle_special_11016_12_b"
    ],
    [
     17,
     "battle_s1_11016_1_1-03"
    ],
    [
     17,
     "battle_s1_11016_1_2-06"
    ],
    [
     24,
     "battle_s1_11016_1_1-01"
    ],
    [
     24,
     "battle_s1_11016_1_1-04"
    ],
    [
     25,
     "battle_s2_11016_1_1-06"
    ],
    [
     25,
     "battle_s2_11016_1_3-04"
    ],
    [
     26,
     "battle_special_11016_3"
    ]
   ]
  },
  {
   "bundle": "383047142af0c49888bd0cbd96ce2a9da7fc34c3f365d4e0a81102be1edfd640",
   "name": "11016_Sinclair_Buffet_PerfectAppearance",
   "pair": [
    "7191c41e66e73770717fcfaa6b0a01fe",
    "f2ca658dcb4d1520a65257441f80672c"
   ],
   "voice": [
    [
     7,
     "battle_s1_11016_2_1-03"
    ],
    [
     7,
     "battle_s1_11016_2_2-01"
    ],
    [
     7,
     "battle_s1_11016_2_3-04"
    ],
    [
     8,
     "battle_s1_11016_2_3"
    ],
    [
     8,
     "battle_s2_11016_2_2"
    ],
    [
     8,
     "battle_s2_11016_2_4"
    ],
    [
     9,
     "battle_s3_11016_2_1"
    ],
    [
     9,
     "battle_s3_11016_2_1-01"
    ],
    [
     9,
     "battle_s3_11016_2_2"
    ],
    [
     9,
     "battle_s3_11016_2_3"
    ],
    [
     10,
     "battle_s2_11016_2_3"
    ],
    [
     10,
     "battle_special_11016_9_a"
    ],
    [
     10,
     "battle_special_11016_9_b_1"
    ],
    [
     11,
     "battle_special_11016_10_a"
    ],
    [
     11,
     "battle_special_11016_10_b"
    ],
    [
     12,
     "battle_s1_11016_2_1-02"
    ],
    [
     12,
     "battle_s2_11016_2_3"
    ],
    [
     13,
     "battle_s3_11016_2_1-01"
    ],
    [
     13,
     "battle_s3_11016_2_2-01"
    ],
    [
     13,
     "battle_s3_11016_2_3-01"
    ],
    [
     14,
     "battle_special_11016_10_a"
    ],
    [
     14,
     "battle_special_11016_10_b"
    ],
    [
     16,
     "battle_s1_11016_2_3-01"
    ],
    [
     17,
     "battle_s1_11016_2_2-02"
    ],
    [
     17,
     "battle_s1_11016_2_2-03"
    ],
    [
     17,
     "battle_s1_11016_2_2-04"
    ],
    [
     17,
     "battle_s1_11016_2_2-05"
    ],
    [
     37,
     "battle_s1_11016_2_1-01"
    ],
    [
     37,
     "battle_s1_11016_2_1-05"
    ]
   ]
  }
 ],
 "11017": [
  {
   "bundle": "e006326fab5d4fb32f55477b4bb668aa3a71c87d5269b37087923843cc8a53ad",
   "name": "11017_Sinclair_WedgeAppearance",
   "pair": [
    "d2baf4050640a0fbc8de81c3637b468c",
    "9b62776ea64842e12c152b1a4fe80a20"
   ],
   "voice": [
    [
     7,
     "battle_s2_11017_1_2"
    ],
    [
     7,
     "battle_special_11017_3_1-01"
    ],
    [
     8,
     "battle_s2_11017_1_1"
    ],
    [
     8,
     "battle_s2_11017_1_4"
    ],
    [
     9,
     "battle_s2_11017_1_1-01"
    ],
    [
     9,
     "battle_s2_11017_1_2-01"
    ],
    [
     9,
     "battle_s2_11017_1_3"
    ],
    [
     9,
     "battle_s2_11017_1_3-01"
    ],
    [
     9,
     "battle_s3_11017_1"
    ],
    [
     9,
     "battle_special_11017_3_1"
    ],
    [
     10,
     "battle_special_10316_1"
    ],
    [
     10,
     "battle_special_11017_1_1"
    ],
    [
     10,
     "battle_special_11017_1_3"
    ],
    [
     10,
     "battle_special_11017_5_3"
    ],
    [
     11,
     "battle_s2_10316_1_1-01"
    ],
    [
     11,
     "battle_s2_11017_1_1-01"
    ],
    [
     11,
     "battle_s2_11017_1_2-01"
    ],
    [
     11,
     "battle_special_10316_3"
    ],
    [
     11,
     "battle_special_10316_4_1"
    ],
    [
     11,
     "battle_special_10316_4_1-01"
    ],
    [
     11,
     "battle_special_10316_4_2-01"
    ],
    [
     11,
     "battle_special_10316_4_4-01"
    ],
    [
     11,
     "battle_special_10316_4_5"
    ],
    [
     11,
     "battle_special_11017_3_1-01"
    ],
    [
     11,
     "battle_special_11017_3_2-01"
    ],
    [
     11,
     "battle_special_11017_3_4"
    ],
    [
     11,
     "battle_special_11017_3_5"
    ],
    [
     11,
     "battle_special_11017_3_9"
    ],
    [
     12,
     "battle_special_10316_5"
    ],
    [
     12,
     "battle_special_10316_6_3"
    ],
    [
     12,
     "battle_special_11017_5_8"
    ],
    [
     12,
     "battle_special_11017_5_9"
    ],
    [
     13,
     "battle_special_11017_5_8"
    ],
    [
     13,
     "battle_special_11017_5_9"
    ],
    [
     17,
     "battle_s2_11017_1_2-01"
    ],
    [
     17,
     "battle_special_11017_5_1-01"
    ],
    [
     17,
     "battle_special_11017_5_2-01"
    ],
    [
     37,
     "battle_special_11017_5_4"
    ]
   ]
  }
 ],
 "11101": [
  {
   "bundle": "d5692fc140e85b336d4dfbf51fe3d59fb4911808ad67d5e77bc6a52a168dce97",
   "name": "11101_Outis_BaseAppearance",
   "pair": [
    "223444133399038a3367553fd8c6077e",
    "c0447426ebadcbc132908667cd2979e9"
   ],
   "voice": [
    [
     8,
     "battle_s2_11101_1_1"
    ],
    [
     8,
     "battle_s2_11101_1_2"
    ],
    [
     9,
     "battle_s3_11101_1"
    ]
   ]
  }
 ],
 "11102": [
  {
   "bundle": "d5692fc140e85b336d4dfbf51fe3d59fb4911808ad67d5e77bc6a52a168dce97",
   "name": "11102_Outis_SwordGroupAppearance",
   "pair": [
    "223444133399038a3367553fd8c6077e",
    "c0447426ebadcbc132908667cd2979e9"
   ],
   "voice": [
    [
     8,
     "battle_s2_11102_1_1"
    ],
    [
     8,
     "battle_s2_11102_1_2"
    ],
    [
     9,
     "battle_s3_11102_1_1"
    ],
    [
     9,
     "battle_s3_11102_1_2"
    ]
   ]
  }
 ],
 "11103": [
  {
   "bundle": "d5692fc140e85b336d4dfbf51fe3d59fb4911808ad67d5e77bc6a52a168dce97",
   "name": "11103_Outis_GCorpAppearance",
   "pair": [
    "223444133399038a3367553fd8c6077e",
    "c0447426ebadcbc132908667cd2979e9"
   ],
   "voice": [
    [
     7,
     "battle_s2_11103_1"
    ],
    [
     9,
     "battle_s3_11103_1"
    ]
   ]
  }
 ],
 "11104": [
  {
   "bundle": "d5692fc140e85b336d4dfbf51fe3d59fb4911808ad67d5e77bc6a52a168dce97",
   "name": "11104_Outis_SevenAssoAppearance",
   "pair": [
    "223444133399038a3367553fd8c6077e",
    "c0447426ebadcbc132908667cd2979e9"
   ],
   "voice": [
    [
     7,
     "battle_s2_11104_1_1-01"
    ],
    [
     8,
     "battle_s2_11104_1_1"
    ],
    [
     8,
     "battle_s2_11104_1_2"
    ],
    [
     8,
     "battle_s2_11104_1_3"
    ],
    [
     9,
     "battle_s2_11104_1_3-01"
    ],
    [
     9,
     "battle_s3_11104_1"
    ]
   ]
  }
 ],
 "11105": [
  {
   "bundle": "cfd141a03d5128c50f9bb36681d97a2df8ad5e86b6e6f8c04e5209bd98fb7c62",
   "name": "11105_Outis_OlgaAppearance",
   "pair": [
    "0f9c88ebb22bc2ff5410bd2e7fbc52bd",
    "9130f742733a8f5bdf067aa2d84dd731"
   ],
   "voice": [
    [
     7,
     "battle_s2_11105_1_2"
    ],
    [
     8,
     "battle_s2_11105_1_1-02"
    ],
    [
     8,
     "battle_s2_11105_1_2-02"
    ],
    [
     9,
     "battle_s3_11105_1_1-01"
    ],
    [
     9,
     "battle_s3_11105_1_2"
    ],
    [
     9,
     "battle_s3_11105_1_3-01"
    ],
    [
     9,
     "battle_s3_11105_1_4"
    ]
   ]
  }
 ],
 "11106": [
  {
   "bundle": "6f349b78e9d44b69c2a2b4228c413a69a52be99573e49a04ae40fbf9d01b86c7",
   "name": "11106_Outis_CinqAppearance",
   "pair": [
    "386bfdea4c91d114268aae83460d3ff3",
    "59d532f327566c33b6da7a1f6f674606"
   ],
   "voice": [
    [
     7,
     "battle_s2,3_11106_1_1"
    ],
    [
     7,
     "battle_s2,3_11106_1_1-01"
    ],
    [
     8,
     "battle_s2,3_11106_1_1-02"
    ],
    [
     8,
     "battle_s2,3_11106_1_4-02"
    ],
    [
     9,
     "battle_s2,3_11106_1_2-01"
    ],
    [
     9,
     "battle_s2,3_11106_1_4-01"
    ],
    [
     17,
     "battle_s2,3_11106_1_1-02"
    ]
   ]
  }
 ],
 "11107": [
  {
   "bundle": "2824f69bbb33a6a525682c9821536463e9aa64514bb9e7206260dfc6796aaddc",
   "name": "11107_Outis_DerFreischutzAppearance",
   "pair": [
    "9c1258939a7398ed60c30b073e87fe39",
    "94cc64ffab3ad6c578ffab02356210ed"
   ],
   "voice": [
    [
     7,
     "battle_s0_11107_1"
    ],
    [
     7,
     "battle_s0_11107_1-03"
    ],
    [
     8,
     "battle_s0_11107_1-05"
    ],
    [
     8,
     "battle_s2_11107_1_1-01"
    ],
    [
     9,
     "battle_s0_11107_1-04"
    ],
    [
     9,
     "battle_s3_11107_1_2"
    ],
    [
     10,
     "battle_s0_11107_1-01"
    ],
    [
     10,
     "battle_s3_11107_1_2-01"
    ],
    [
     11,
     "battle_s0_11107_1-02"
    ],
    [
     11,
     "battle_s3_11107_1_1"
    ],
    [
     11,
     "battle_s3_11107_1_2-02"
    ],
    [
     17,
     "battle_s0_11107_1-07"
    ]
   ]
  }
 ],
 "11108": [
  {
   "bundle": "52a4f8589b995e2d8be9a74f134ed2877709395c84ab777df630ceca34ca4215",
   "name": "11108_Outis_JosephineAppearance",
   "pair": [
    "41912209543ae5c32aa36dba4ac7bce7",
    "ca36fc44bd8dfefe0bbbdc7f6214b235"
   ],
   "voice": [
    [
     7,
     "battle_s2_11108_1_1_1"
    ],
    [
     7,
     "battle_s2_11108_1_1_4-01"
    ],
    [
     8,
     "battle_s2_11108_1_1_3"
    ],
    [
     8,
     "battle_s2_11108_1_1_4-02"
    ],
    [
     8,
     "battle_s3_11108_1_1_3"
    ],
    [
     9,
     "battle_s3_11108_1_1_4-02"
    ],
    [
     9,
     "battle_s3_11108_1_2-01"
    ],
    [
     9,
     "battle_s3_11108_1_2-1"
    ],
    [
     17,
     "battle_s3_11108_1_1_4-03"
    ]
   ]
  }
 ],
 "11109": [
  {
   "bundle": "e114526cb0f38285ddc0528b53302557add1febaffa24b9a7fbfae311a199cca",
   "name": "11109_Outis_RingFingerAppearance",
   "pair": [
    "942f784d3d97565fab061b2d069315a9",
    "387040a056f235b81336af9ff6e254c3"
   ],
   "voice": [
    [
     7,
     "battle_s2_11109_1"
    ],
    [
     7,
     "battle_s2_11109_1-04"
    ],
    [
     8,
     "battle_s2_11109_1-04"
    ],
    [
     8,
     "battle_s2_11109_1-05"
    ],
    [
     8,
     "battle_s2_11109_1-06"
    ],
    [
     9,
     "battle_s2_11109_1-02"
    ],
    [
     9,
     "battle_s2_11109_1-07"
    ],
    [
     9,
     "battle_s3_11109_1_2-01"
    ],
    [
     9,
     "battle_s3_11109_1_2-02"
    ],
    [
     9,
     "battle_s3_11109_1_3-01"
    ],
    [
     17,
     "battle_s2_11109_1"
    ],
    [
     17,
     "battle_s2_11109_1-04"
    ]
   ]
  }
 ],
 "11110": [
  {
   "bundle": "841f1ba8d73b1c10f264da938f1e47f9b6128ba3bf868b12432a21b28f43b9ed",
   "name": "11110_Outis_WCorpAppearance",
   "pair": [
    "ad8dbc34c058d9408c139e4c275a0772",
    "5c009d8f4c87c6f708fbae5e65857d2f"
   ],
   "voice": [
    [
     7,
     "battle_s2_11110_1_2-01"
    ],
    [
     7,
     "battle_s3_11110_1_2-02"
    ],
    [
     8,
     "battle_s2_11110_1_3-01"
    ],
    [
     8,
     "battle_s2_11110_1_4"
    ],
    [
     9,
     "battle_s3_11110_1_1-02"
    ],
    [
     9,
     "battle_s3_11110_1_2-02"
    ],
    [
     9,
     "battle_s3_11110_1_3"
    ],
    [
     9,
     "battle_s3_11110_1_4"
    ],
    [
     17,
     "battle_s3_11110_1_1"
    ],
    [
     17,
     "battle_s3_11110_1_2"
    ]
   ]
  }
 ],
 "11111": [
  {
   "bundle": "366eb90ee32a2be2519a62f414e686432d35a558ffc131536b26b15b1cd2bd37",
   "name": "11111_Outis_BarberAppearance",
   "pair": [
    "d42743c2b0d91403169eba5a1331e6b3",
    "e4b715c6904c9d250b4e01a5ebce7a11"
   ],
   "voice": [
    [
     7,
     "battle_s2_11111_1_1"
    ],
    [
     7,
     "battle_s2_11111_1_3-01"
    ],
    [
     8,
     "battle_s3_11111_1_2-02"
    ],
    [
     8,
     "battle_s3_11111_1_3-02"
    ],
    [
     8,
     "battle_s3_11111_1_5-02"
    ],
    [
     9,
     "battle_s2_11105_1_2-01"
    ],
    [
     9,
     "battle_s3_11111_1_1-01"
    ],
    [
     9,
     "battle_s3_11111_1_4-01"
    ],
    [
     9,
     "battle_s3_11111_1_5"
    ],
    [
     17,
     "battle_s2_11111_1_3"
    ],
    [
     17,
     "battle_s3_11111_1_5-01"
    ]
   ]
  }
 ],
 "11112": [
  {
   "bundle": "b317985df802384ac15489fc7ff19c751a1f4f9f837549e3c43abebab93ade0b",
   "name": "11112_Outis_BlackHand_MaoAppearance",
   "pair": [
    "ebfd59afd7b437d0e1f3b12745ee55e5",
    "c128c892e351b0a9d93893244141e813"
   ],
   "voice": [
    [
     7,
     "battle_s2_11112_1_1-03"
    ],
    [
     7,
     "battle_s2_11112_1_2-02"
    ],
    [
     7,
     "battle_s2_11112_1_2-03"
    ],
    [
     8,
     "battle_s2_11112_1_1-01"
    ],
    [
     8,
     "battle_s2_11112_1_1-03"
    ],
    [
     8,
     "battle_s2_11112_1_2-04"
    ],
    [
     8,
     "battle_s3_11112_1_1"
    ],
    [
     9,
     "battle_s2_11112_1_1"
    ],
    [
     9,
     "battle_s2_11112_1_1-01"
    ],
    [
     9,
     "battle_s2_11112_1_1-03"
    ],
    [
     9,
     "battle_s2_11112_1_2-01"
    ],
    [
     9,
     "battle_s3_11112_1_1"
    ],
    [
     9,
     "battle_s3_11112_1_2-02"
    ],
    [
     9,
     "battle_s3_11112_1_3-01"
    ],
    [
     10,
     "battle_s2_11112_1_1-03"
    ],
    [
     17,
     "battle_s2_11112_1_1-01"
    ],
    [
     17,
     "battle_s2_11112_1_1-04"
    ],
    [
     17,
     "battle_s3_11112_1_1-02"
    ]
   ]
  }
 ],
 "11113": [
  {
   "bundle": "cd3f5ab328405ab90d1e874ac454eca822b94da6710fea5c68f2343116cc8604",
   "name": "11113_Outis_Tcorp_ThirdAppearance",
   "pair": [
    "7fc445854ee7770c8d548ae2e1d7e357",
    "97a824164faf690181bd48621818358a"
   ],
   "voice": [
    [
     7,
     "battle_s2_11113_1_1"
    ],
    [
     7,
     "battle_s2_11113_1_3"
    ],
    [
     8,
     "battle_s2_11113_1_1-01"
    ],
    [
     8,
     "battle_s2_11113_1_2-01"
    ],
    [
     8,
     "battle_s2_11113_1_3-01"
    ],
    [
     9,
     "battle_s2_11113_1_1"
    ],
    [
     9,
     "battle_s3_11113_1_1"
    ],
    [
     9,
     "battle_s3_11113_1_2"
    ],
    [
     9,
     "battle_s3_11113_1_3-02"
    ],
    [
     10,
     "battle_s2_11113_1_1-01"
    ],
    [
     17,
     "battle_s2_11113_1_1"
    ],
    [
     17,
     "battle_s2_11113_1_3"
    ],
    [
     17,
     "battle_s2_11113_1_3-01"
    ],
    [
     37,
     "battle_s2_11113_1_1-01"
    ],
    [
     37,
     "battle_s2_11113_1_3"
    ],
    [
     37,
     "battle_s3_11113_1_3-02"
    ]
   ]
  }
 ],
 "11114": [
  {
   "bundle": "4bf45e2410161168d262ae32879db47da88c6fd7f8d664e8b3275bb9082fbea4",
   "name": "11114_Outis_LCAAppearance",
   "pair": [
    "c29d865fa1eb4f87faad30740b191eb5",
    "d6ff383a2e9a75c32bcc71ed069c4fe9"
   ],
   "voice": [
    [
     7,
     "battle_s2_11114_1_1"
    ],
    [
     7,
     "battle_s2_11114_1_2"
    ],
    [
     7,
     "battle_s2_11114_1_2-01"
    ],
    [
     8,
     "battle_s2_11114_1_1-03"
    ],
    [
     8,
     "battle_s2_11114_1_2-03"
    ],
    [
     8,
     "battle_s2_11114_1_3-02"
    ],
    [
     9,
     "battle_s2_11114_1_3-01"
    ],
    [
     9,
     "battle_s3_11114_1_1-01-1"
    ],
    [
     9,
     "battle_s3_11114_1_3"
    ],
    [
     9,
     "battle_s3_11114_1_4-01"
    ],
    [
     17,
     "battle_s2_11114_1_1-03"
    ],
    [
     17,
     "battle_s2_11114_1_2"
    ],
    [
     17,
     "battle_s2_11114_1_2-01"
    ],
    [
     20,
     "battle_special_11114_4"
    ],
    [
     37,
     "battle_s2_11114_1_3-01"
    ],
    [
     37,
     "battle_special_11114_3"
    ]
   ]
  }
 ],
 "11115": [
  {
   "bundle": "30eb3442d5f6162767be5ed53dcf5529cb2601f539286a4a139b88365f234559",
   "name": "11115_Outis_Middle_FatherAppearance",
   "pair": [
    "e006e495fc2a4de2c3593dd63d4e7bb5",
    "0b0561490e736f120efcfa2410dea1a7"
   ],
   "voice": [
    [
     7,
     "battle_s1_11115_1-02"
    ],
    [
     7,
     "battle_s2_11115_1_1-01"
    ],
    [
     8,
     "battle_s1_11115_1-04"
    ],
    [
     8,
     "battle_s2_11115_1_1-02"
    ],
    [
     8,
     "battle_s2_11115_1_2-01"
    ],
    [
     8,
     "battle_s2_11115_1_3-01"
    ],
    [
     9,
     "battle_s2_11115_1_3-03"
    ],
    [
     9,
     "battle_s3_11115_1_1"
    ],
    [
     9,
     "battle_s3_11115_1_2"
    ],
    [
     10,
     "battle_special_11115_1"
    ],
    [
     10,
     "battle_special_11115_2_1"
    ],
    [
     11,
     "battle_s1_11115_1-02"
    ],
    [
     11,
     "battle_s1_11115_1-04"
    ],
    [
     11,
     "battle_s2_11115_1_3-01"
    ],
    [
     12,
     "battle_special_11115_2_1"
    ],
    [
     12,
     "battle_special_11115_2_2"
    ],
    [
     12,
     "battle_special_11115_2_3"
    ],
    [
     13,
     "battle_s1_11115_1-03"
    ],
    [
     13,
     "battle_s2_11115_1_2-01"
    ],
    [
     13,
     "battle_s2_11115_1_2-03"
    ],
    [
     13,
     "battle_s2_11115_1_3-01"
    ],
    [
     13,
     "battle_s2_11115_1_3-02"
    ],
    [
     13,
     "battle_s2_11115_1_3-03"
    ],
    [
     13,
     "battle_special_11115_3"
    ],
    [
     14,
     "battle_s2_11115_1_1-03"
    ],
    [
     14,
     "battle_s2_11115_1_2-01"
    ],
    [
     14,
     "battle_s2_11115_1_3-01"
    ],
    [
     14,
     "battle_special_11115_6"
    ],
    [
     15,
     "battle_s2_11115_1_1-01"
    ],
    [
     15,
     "battle_s2_11115_1_2-02"
    ],
    [
     16,
     "battle_s1_11115_1-03"
    ],
    [
     16,
     "battle_s2_11115_1_3-03"
    ],
    [
     16,
     "battle_special_11115_3"
    ],
    [
     17,
     "battle_s1_11115_1-02"
    ],
    [
     17,
     "battle_s1_11115_1-04"
    ],
    [
     17,
     "battle_s2_11115_1_2-01"
    ],
    [
     17,
     "battle_s2_11115_1_2-02"
    ],
    [
     17,
     "battle_s2_11115_1_2-03"
    ],
    [
     24,
     "battle_special_11115_10_1-01"
    ],
    [
     24,
     "battle_special_11115_10_1-02"
    ],
    [
     24,
     "battle_special_11115_10_2-03"
    ],
    [
     24,
     "battle_special_11115_9"
    ],
    [
     24,
     "battle_special_11115_9-01"
    ],
    [
     37,
     "battle_s2_11115_1_1-01"
    ],
    [
     37,
     "battle_s2_11115_1_2-02"
    ]
   ]
  }
 ],
 "11116": [
  {
   "bundle": "ba8c06f2974705acc62b789cb9ae848df1c50f63ec1364f9a87c9b911c457616",
   "name": "11116_Outis_Wedge_OscarAppearance",
   "pair": [
    "5eba2016d563975f190015dc1bab2ec7",
    "7c04bf947a5797556881a65f849c853c"
   ],
   "voice": [
    [
     7,
     "battle_s2_11116_1_1"
    ],
    [
     7,
     "battle_s2_11116_1_1-01"
    ],
    [
     8,
     "battle_s2_11116_1_3"
    ],
    [
     9,
     "battle_s3_11116_1_1"
    ],
    [
     9,
     "battle_s3_11116_1_1-02"
    ],
    [
     9,
     "battle_s3_11116_1_2"
    ],
    [
     10,
     "battle_s2_11116_1_2-01"
    ],
    [
     10,
     "battle_s2_11116_1_3-01"
    ],
    [
     11,
     "battle_special_10316_6_2"
    ],
    [
     11,
     "battle_special_10316_9"
    ],
    [
     11,
     "battle_special_11017_5_6"
    ],
    [
     11,
     "battle_special_11017_9"
    ],
    [
     11,
     "battle_special_11116_3_2"
    ],
    [
     13,
     "battle_special_11116_3_2"
    ],
    [
     14,
     "battle_s3_11116_1_1"
    ],
    [
     15,
     "battle_s3_11116_1_1"
    ],
    [
     15,
     "battle_s3_11116_1_1-02"
    ],
    [
     15,
     "battle_s3_11116_1_2"
    ],
    [
     15,
     "battle_s3_11216_1_4"
    ],
    [
     15,
     "battle_special_11216_4_2"
    ],
    [
     16,
     "85SV-065_1"
    ],
    [
     16,
     "battle_endcommand_10216_1"
    ],
    [
     16,
     "battle_s3_11116_1_1-01"
    ],
    [
     16,
     "battle_special_10316_10"
    ],
    [
     16,
     "battle_special_11017_10"
    ],
    [
     16,
     "formation_11216_1"
    ],
    [
     17,
     "battle_s2_11116_1_1-01"
    ],
    [
     17,
     "battle_s2_11116_1_2"
    ],
    [
     24,
     "battle_s3_11116_1_1"
    ],
    [
     37,
     "battle_s3_11116_1_1"
    ]
   ]
  }
 ],
 "11201": [
  {
   "bundle": "f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103",
   "name": "11201_Gregor_BaseAppearance",
   "pair": [
    "3847af8419e2a23bf023b1404cd965d3",
    "55abb00848cba3c9fe7daa20e276d3e5"
   ],
   "voice": [
    [
     8,
     "battle_s2_11201_1"
    ],
    [
     9,
     "battle_s3_11201_1_1"
    ],
    [
     9,
     "battle_s3_11201_1_2"
    ]
   ]
  }
 ],
 "11202": [
  {
   "bundle": "f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103",
   "name": "11202_Gregor_LiuAssoAppearance",
   "pair": [
    "3847af8419e2a23bf023b1404cd965d3",
    "55abb00848cba3c9fe7daa20e276d3e5"
   ],
   "voice": [
    [
     8,
     "battle_s2_11202_1_1"
    ],
    [
     8,
     "battle_s2_11202_1_2"
    ],
    [
     8,
     "battle_s2_11202_1_3"
    ],
    [
     9,
     "battle_s3_11202_1_1"
    ],
    [
     9,
     "battle_s3_11202_1_2"
    ],
    [
     9,
     "battle_s3_11202_1_3"
    ],
    [
     9,
     "battle_s3_11202_1_4"
    ]
   ]
  }
 ],
 "11203": [
  {
   "bundle": "f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103",
   "name": "11203_Gregor_TommyAppearance",
   "pair": [
    "3847af8419e2a23bf023b1404cd965d3",
    "55abb00848cba3c9fe7daa20e276d3e5"
   ],
   "voice": [
    [
     8,
     "battle_s2_11203_1"
    ],
    [
     9,
     "battle_s3_11203_1_1"
    ],
    [
     9,
     "battle_s3_11203_1_2"
    ],
    [
     9,
     "battle_s3_11203_1_4"
    ]
   ]
  }
 ],
 "11204": [
  {
   "bundle": "f083c0a8ce481c1d10b4bc45ee81b5b93a5d95afad6817c20f44915a727b8103",
   "name": "11204_Gregor_JackAppearance",
   "pair": [
    "3847af8419e2a23bf023b1404cd965d3",
    "55abb00848cba3c9fe7daa20e276d3e5"
   ],
   "voice": [
    [
     8,
     "battle_s2_11204_1"
    ],
    [
     9,
     "battle_s3_11204_1_1"
    ],
    [
     9,
     "battle_s3_11204_1_2"
    ],
    [
     9,
     "battle_s3_11204_1_3"
    ],
    [
     9,
     "battle_s3_11204_1_4"
    ]
   ]
  }
 ],
 "11205": [
  {
   "bundle": "1d61697319448f2bd66b989ea0356de0221bcf14b6dc3a38e4acf29f8baa8502",
   "name": "11205_Gregor_ChainsawFixerAppearance",
   "pair": [
    "dcf16427cef0edbcc75e92fa97c8713d",
    "8aca0972942d7e6ce9710a8d2e0cc56b"
   ],
   "voice": [
    [
     8,
     "battle_s2_11205_1"
    ],
    [
     8,
     "battle_s2_11205_1-01"
    ],
    [
     9,
     "battle_s3_11205_1_1-01"
    ],
    [
     9,
     "battle_s3_11205_1_2-01"
    ],
    [
     9,
     "battle_s3_11205_1_4-01"
    ]
   ]
  }
 ],
 "11206": [
  {
   "bundle": "910146f0b6ffbd545b2b93cf73e45429ff889356bc933268fc1631efc92c153e",
   "name": "11206_Gregor_ZweiAppearance",
   "pair": [
    "61f7e3d9c8cb23fe8209cf299571841e",
    "96a64c5161061bd5cfc6990f1a870f8a"
   ],
   "voice": [
    [
     7,
     "battle_s2_11206_1_1_2"
    ],
    [
     8,
     "battle_s2_11206_1_1"
    ],
    [
     8,
     "battle_s2_11206_1_1_2"
    ],
    [
     8,
     "battle_s2_11206_1_1_3"
    ],
    [
     8,
     "battle_s2_11206_1_1_4"
    ],
    [
     9,
     "battle_s3_11206_1_1-01"
    ],
    [
     9,
     "battle_s3_11206_1_1-02"
    ],
    [
     9,
     "battle_s3_11206_1_1_03_1"
    ],
    [
     9,
     "battle_s3_11206_1_2"
    ]
   ]
  }
 ],
 "11207": [
  {
   "bundle": "156979be16d598bfabcb174595599fffe35c1a54012ee5eb79bcb1c16af2339e",
   "name": "11207_Gregor_SmeeAppearance",
   "pair": [
    "22e1648902016465a122cc6b68b69991",
    "7b694cca1b2cb0f2a8dd5d4cf86b8245"
   ],
   "voice": [
    [
     7,
     "battle_s2_11207_1_01"
    ],
    [
     8,
     "battle_s2_11207_1_04"
    ],
    [
     8,
     "battle_s2_11207_1_08"
    ],
    [
     9,
     "battle_s2_11207_1_09"
    ],
    [
     9,
     "battle_s3_11207_1_01"
    ],
    [
     17,
     "battle_s2_11207_1_02"
    ]
   ]
  }
 ],
 "11208": [
  {
   "bundle": "14a388ea57631144ba4451b1e2b2fcb9efce0d679a3fe6857686d3143183fb12",
   "name": "11208_Gregor_KurokumoAppearance",
   "pair": [
    "d3a8720e0c0b168c52b9f61a3f3b023b",
    "bdc2a745dfbba374d8495466454a7a27"
   ],
   "voice": [
    [
     7,
     "battle_s2_11208_1_1-03"
    ],
    [
     8,
     "battle_s2_11208_1_1-01"
    ],
    [
     8,
     "battle_s2_11208_1_1-02"
    ],
    [
     9,
     "battle_s3_11208_1_1"
    ],
    [
     9,
     "battle_s3_11208_1_2-01"
    ],
    [
     9,
     "battle_s3_11208_1_3"
    ],
    [
     17,
     "battle_s2_11208_1_2-02"
    ]
   ]
  }
 ],
 "11209": [
  {
   "bundle": "43fb92e96231db42edb458e8657bae6448da39724db80a9b16521e299c0aa437",
   "name": "11209_Gregor_LintonAppearance",
   "pair": [
    "09943c47226c3978e49ac371b60dc10c",
    "662ee3f12934e3bb5b9dae5779770094"
   ],
   "voice": [
    [
     7,
     "battle_s2_11209_1_1_1-01"
    ],
    [
     8,
     "battle_s2_11209_1_1_2-02"
    ],
    [
     8,
     "battle_s2_11209_1_2_2-01"
    ],
    [
     9,
     "battle_s3_11209_1"
    ],
    [
     9,
     "battle_s3_11209_2"
    ],
    [
     17,
     "battle_s2_11209_1_1_2"
    ]
   ]
  }
 ],
 "11210": [
  {
   "bundle": "28fe63af26f251e55cd16ca91def780bb006c5ab957e1c20bc954cb317724a63",
   "name": "11210_Gregor_PriestAppearance",
   "pair": [
    "dbdfedfe2eced1e4ffda63fdab4c41d4",
    "530f02bd4a32da3957a8cc5a8fd6b5ef"
   ],
   "voice": [
    [
     7,
     "battle_s2_11210_1-01"
    ],
    [
     7,
     "battle_s2_11210_1-03"
    ],
    [
     7,
     "battle_s2_11210_1-04"
    ],
    [
     8,
     "battle_s2_11210_1-02"
    ],
    [
     8,
     "battle_s2_11210_1-04"
    ],
    [
     8,
     "battle_s2_11210_1-15"
    ],
    [
     9,
     "battle_s2_11210_1-06"
    ],
    [
     9,
     "battle_s3_11210_1-02"
    ],
    [
     17,
     "battle_s2_11210_1-01"
    ],
    [
     17,
     "battle_s2_11210_1-03"
    ],
    [
     17,
     "battle_s2_11210_1-04"
    ],
    [
     37,
     "battle_s2_11210_1-04"
    ],
    [
     37,
     "battle_s2_11210_1-12"
    ]
   ]
  }
 ],
 "11211": [
  {
   "bundle": "72a71860b8768bc820b5ee141a3cfd9de5edd70dbe4258f9210dbce222b33bb2",
   "name": "11211_Gregor_FirePunchAppearance",
   "pair": [
    "0c6d20a0e7a641cd511e6440b4b2389c",
    "eaa990c3f222dcf9c467581ec5963bb9"
   ],
   "voice": [
    [
     7,
     "battle_s2_11211_1_1-01"
    ],
    [
     7,
     "battle_s2_11211_1_2"
    ],
    [
     8,
     "battle_s2_11211_1_2-01"
    ],
    [
     8,
     "battle_s3_11211_1_2-02"
    ],
    [
     9,
     "battle_s3_11211_1_2-03"
    ],
    [
     9,
     "battle_s3_11211_1_2-04"
    ],
    [
     9,
     "battle_s3_11211_1_3"
    ],
    [
     9,
     "battle_s3_11211_1_3-03"
    ],
    [
     10,
     "battle_s3_11211_1_2-02"
    ],
    [
     10,
     "battle_s3_11211_1_2-05"
    ],
    [
     17,
     "battle_s3_11211_1_2"
    ],
    [
     17,
     "battle_s3_11211_1_2-01"
    ],
    [
     17,
     "battle_s3_11211_1_2-02"
    ]
   ]
  }
 ],
 "11212": [
  {
   "bundle": "e1eac564bc320eeabead2d792389c75f3e84d50eb0293586aecc01ae02364ceb",
   "name": "11212_Gregor_Heishou_SiAppearance",
   "pair": [
    "f60d53f5b26bf63fc65f333a80236fc4",
    "7e69f29698589592d5a62cef0527f735"
   ],
   "voice": [
    [
     7,
     "battle_s2_11212_1_1-01"
    ],
    [
     7,
     "battle_s2_11212_1_2"
    ],
    [
     8,
     "battle_s2_11212_1_1-02"
    ],
    [
     8,
     "battle_s2_11212_1_2"
    ],
    [
     8,
     "battle_s2_11212_1_3-03"
    ],
    [
     9,
     "battle_s3_11212_1_3"
    ],
    [
     17,
     "battle_s2_11212_1_1-01"
    ],
    [
     17,
     "battle_s2_11212_1_2"
    ],
    [
     17,
     "battle_s2_11212_1_2-03"
    ],
    [
     37,
     "battle_s2_11212_1_3"
    ],
    [
     37,
     "battle_s3_11212_1_1"
    ]
   ]
  }
 ],
 "11213": [
  {
   "bundle": "d903983c54bb209aac1903b2d8d5f8f0965c89bbc5c2d08b43185aa7b58b6b3f",
   "name": "11213_Gregor_AllenAppearance",
   "pair": [
    "d85ed5cfa36152dd86bfd3ad1747c31f",
    "ea5e2ae3db670f97f2f58aba634cee2b"
   ],
   "voice": [
    [
     7,
     "battle_s2_11213_1_1"
    ],
    [
     7,
     "battle_s2_11213_1_1-02"
    ],
    [
     7,
     "battle_s2_11213_1_2-01"
    ],
    [
     8,
     "battle_s2_11213_1_1-04"
    ],
    [
     8,
     "battle_s2_11213_1_2-03"
    ],
    [
     8,
     "battle_s2_11213_1_2-04"
    ],
    [
     9,
     "battle_s3_11213_1_2-02"
    ],
    [
     9,
     "battle_s3_11213_1_3"
    ],
    [
     9,
     "battle_s3_11213_1_3-03"
    ],
    [
     9,
     "battle_s3_11213_1_4"
    ],
    [
     9,
     "battle_s3_11213_1_5"
    ],
    [
     10,
     "battle_special_11213_3"
    ],
    [
     10,
     "battle_special_11213_4"
    ],
    [
     10,
     "battle_special_11213_5"
    ],
    [
     10,
     "battle_special_11213_6"
    ],
    [
     10,
     "battle_special_11213_7"
    ],
    [
     10,
     "battle_special_11213_8"
    ],
    [
     11,
     "battle_s3_11213_1_5-01"
    ],
    [
     17,
     "battle_s3_11213_1_1-02"
    ],
    [
     17,
     "battle_s3_11213_1_1-03"
    ],
    [
     37,
     "battle_s3_11213_1_3-02"
    ]
   ]
  }
 ],
 "11214": [
  {
   "bundle": "5cac1c5ab939955b56b0d923bfa2aff28c17a3208a16d45c24e513a489cc904e",
   "name": "11214_Gregor_BigBird_LampAppearance",
   "pair": [
    "4cc6cceee15004b1296ec9462d86c5fe",
    "434f79a44aae92f68b66195666ce33dd"
   ],
   "voice": [
    [
     7,
     "battle_s2_11214_1_1-01"
    ],
    [
     7,
     "battle_s2_11214_1_1-02"
    ],
    [
     8,
     "battle_s2_11214_1_2"
    ],
    [
     8,
     "battle_s2_11214_1_2-01"
    ],
    [
     8,
     "battle_s2_11214_1_3-02"
    ],
    [
     8,
     "battle_s2_11214_1_4-01"
    ],
    [
     9,
     "battle_s3_11214_1_5"
    ],
    [
     10,
     "battle_s3_11214_1_6"
    ],
    [
     17,
     "battle_s3_11214_1_3"
    ],
    [
     17,
     "battle_s3_11214_1_3-01"
    ],
    [
     37,
     "battle_s2_11214_1_2-01"
    ],
    [
     37,
     "battle_s2_11214_1_3"
    ],
    [
     37,
     "battle_s3_11214_1_1-01"
    ],
    [
     37,
     "battle_s3_11214_1_2-03"
    ]
   ]
  }
 ],
 "11215": [
  {
   "bundle": "cbef205d19b5d74ce93d27d9f7f11b1e7dfc8e53644c9821c5be34d4e5f2af35",
   "name": "11215_Gregor_ElectricCentipedeAppearacne",
   "pair": [
    "b8f6a5cd32297f24f84a2d2b3438e80f",
    "8d932aebdfc34b5c091458edf0ac4b0c"
   ],
   "voice": [
    [
     7,
     "battle_s2_11215_1_1"
    ],
    [
     7,
     "battle_s2_11215_1_1-02"
    ],
    [
     7,
     "battle_s2_11215_1_2-01"
    ],
    [
     7,
     "battle_s2_11215_1_3"
    ],
    [
     8,
     "battle_s2_11215_1_2-03"
    ],
    [
     8,
     "battle_s2_11215_1_3-01"
    ],
    [
     9,
     "battle_s2_11215_1_2-02"
    ],
    [
     9,
     "battle_s2_11215_1_3-02"
    ],
    [
     9,
     "battle_s3_11215_1_3"
    ],
    [
     10,
     "battle_s3_11215_1_2-01"
    ],
    [
     10,
     "battle_special_11215_1"
    ],
    [
     10,
     "battle_special_11215_1-01"
    ],
    [
     17,
     "battle_s2_11215_1_1"
    ],
    [
     17,
     "battle_s2_11215_1_3"
    ],
    [
     17,
     "battle_s3_11215_1_1-02"
    ],
    [
     37,
     "battle_s2_11215_1_3-04"
    ]
   ]
  }
 ],
 "11216": [
  {
   "bundle": "44d98413fa9c5a1c17f371c694879cbd449130fb47e4c2da0e78ad36d93db020",
   "name": "11216_Gregor_SalvadorAppearance",
   "pair": [
    "640a74651c0ab352b6517589a6a68b2f",
    "f11a557fe4bc737f1f57b75773612ba1"
   ],
   "voice": [
    [
     7,
     "battle_s1_11216_1_1-01"
    ],
    [
     7,
     "battle_s1_11216_1_2-02"
    ],
    [
     7,
     "battle_s1_11216_1_3-01"
    ],
    [
     8,
     "battle_s1_11216_1_1-04"
    ],
    [
     8,
     "battle_s1_11216_1_2-03"
    ],
    [
     8,
     "battle_s2_11216_1_3"
    ],
    [
     8,
     "battle_s2_11216_1_5"
    ],
    [
     8,
     "battle_s2_11216_1_6"
    ],
    [
     8,
     "battle_special_11216_4_2"
    ],
    [
     9,
     "battle_s3_11216_1_1"
    ],
    [
     9,
     "battle_s3_11216_1_2"
    ],
    [
     9,
     "battle_s3_11216_1_3"
    ],
    [
     9,
     "battle_s3_11216_1_4"
    ],
    [
     9,
     "battle_s3_11216_1_5"
    ],
    [
     10,
     "battle_s1_11216_1_3-01"
    ],
    [
     10,
     "battle_s2_11216_1_1"
    ],
    [
     10,
     "battle_s2_11216_1_2"
    ],
    [
     10,
     "battle_special_11216_4_2"
    ],
    [
     10,
     "battle_special_11216_4_3"
    ],
    [
     10,
     "battle_special_11216_4_4"
    ],
    [
     10,
     "battle_special_11216_4_5"
    ],
    [
     11,
     "battle_s1_11216_1_3-02"
    ],
    [
     11,
     "battle_s1_11216_1_3-03"
    ],
    [
     12,
     "battle_s1_11216_1_1-04"
    ],
    [
     12,
     "battle_s1_11216_1_2-03"
    ],
    [
     12,
     "battle_s2_11216_1_5"
    ],
    [
     17,
     "battle_s1_11216_1_1-03"
    ],
    [
     17,
     "battle_s1_11216_1_2-03"
    ],
    [
     17,
     "battle_s1_11216_1_3-04"
    ],
    [
     37,
     "battle_s1_11216_1_1-02"
    ],
    [
     37,
     "battle_s1_11216_1_2-03"
    ]
   ]
  }
 ],
 "11217": [
  {
   "bundle": "415c698d4a6bd1993e920f83df192221428eadfbede5af7345bf07a32a7b7ecb",
   "name": "11217_Gregor_B2FloorManagerAppearance",
   "pair": [
    "802428c86f67eda6c6cbd8565dfd4dfa",
    "2676e25f7609de839a40384af390599e"
   ],
   "voice": [
    [
     7,
     "battle_s2_11217_1_1"
    ],
    [
     7,
     "battle_s2_11217_1_3"
    ],
    [
     7,
     "battle_s2_11217_1_3-02"
    ],
    [
     8,
     "battle_s1_11217_1"
    ],
    [
     8,
     "battle_s1_11217_7"
    ],
    [
     9,
     "battle_s3_11217_1"
    ],
    [
     11,
     "battle_special_11217_3"
    ],
    [
     12,
     "battle_special_11217_1_1"
    ],
    [
     12,
     "battle_special_11217_1_2"
    ],
    [
     17,
     "battle_s1_11217_2"
    ],
    [
     17,
     "battle_s1_11217_3"
    ],
    [
     17,
     "battle_s2_11217_1_2-01"
    ],
    [
     37,
     "battle_s1_11217_4"
    ],
    [
     37,
     "battle_s1_11217_5"
    ]
   ]
  }
 ]
}

_GALLERY={
 "10101": [
  [
   "Voice_Yisang_LCB_10101.json",
   [
    "get_10101_1",
    "lobby_morning_10101_1",
    "lobby_noon_10101_1",
    "lobby_night_10101_1",
    "smalltalk_10101_1",
    "smalltalk_10101_2",
    "smalltalk_10101_3",
    "neglect_10101_1",
    "formation_10101_1",
    "battleentry_10101_1",
    "battle_select_10101_1",
    "battle_endcommand_10101_1",
    "battle_enemy_break_10101_1",
    "battle_break_10101_1",
    "battle_kill_10101_1",
    "battle_allydead_10101_1",
    "choice_success_p_10101_1",
    "choice_fail_n_10101_1",
    "battle_clear_10101_1",
    "battle_clear_ex_10101_1",
    "battle_defeat_10101_1"
   ]
  ]
 ],
 "10102": [
  [
   "Voice_Yisang_Seven6_10102.json",
   [
    "get_10102_1",
    "lobby_morning_10102_1",
    "lobby_noon_10102_1",
    "lobby_night_10102_1",
    "smalltalk_10102_1",
    "smalltalk_10102_2",
    "smalltalk_10102_3",
    "smalltalk_10102_4",
    "smalltalk_10102_5",
    "neglect_10102_1",
    "gacksung_10102_1",
    "formation_10102_1",
    "battleentry_10102_1",
    "battle_select_10102_1",
    "battle_endcommand_10102_1",
    "battle_enemy_break_10102_1",
    "battle_break_10102_1",
    "battle_kill_10102_1",
    "battle_allydead_10102_1",
    "choice_success_p_10102_1",
    "choice_fail_n_10102_1",
    "battle_clear_10102_1",
    "battle_clear_ex_10102_1",
    "battle_defeat_10102_1"
   ]
  ]
 ],
 "10103": [
  [
   "Voice_Yisang_SwordGroup_10103.json",
   [
    "get_10103_1",
    "lobby_morning_10103_1",
    "lobby_noon_10103_1",
    "lobby_night_10103_1",
    "smalltalk_10103_1",
    "smalltalk_10103_2",
    "smalltalk_10103_3",
    "smalltalk_10103_4",
    "smalltalk_10103_5",
    "neglect_10103_1",
    "gacksung_10103_1",
    "formation_10103_1",
    "battleentry_10103_1",
    "battle_select_10103_1",
    "battle_endcommand_10103_1",
    "battle_enemy_break_10103_1",
    "battle_break_10103_1",
    "battle_kill_10103_1",
    "battle_allydead_10103_1",
    "choice_success_p_10103_1",
    "choice_fail_n_10103_1",
    "battle_clear_10103_1",
    "battle_clear_ex_10103_1",
    "battle_defeat_10103_1"
   ]
  ]
 ],
 "10104": [
  [
   "Voice_Yisang_LEGO_10104.json",
   [
    "get_10104_1",
    "lobby_morning_10104_1",
    "lobby_noon_10104_1",
    "lobby_night_10104_1",
    "smalltalk_10104_1",
    "smalltalk_10104_2",
    "smalltalk_10104_3",
    "smalltalk_10104_4",
    "smalltalk_10104_5",
    "neglect_10104_1",
    "gacksung_10104_1",
    "formation_10104_1",
    "battleentry_10104_1",
    "battle_select_10104_1",
    "battle_endcommand_10104_1",
    "battle_enemy_break_10104_1",
    "battle_break_10104_1",
    "battle_kill_10104_1",
    "battle_dead_10104_1",
    "choice_success_p_10104_2",
    "choice_fail_n_10104_1",
    "battle_clear_10104_1",
    "battle_clear_ex_10104_1",
    "battle_defeat_10104_1"
   ]
  ]
 ],
 "10105": [
  [
   "Voice_Yisang_Molar_10105.json",
   [
    "get_10105_1",
    "lobby_morning_10105_1",
    "lobby_noon_10105_1",
    "lobby_night_10105_1",
    "smalltalk_10105_1",
    "smalltalk_10105_2",
    "smalltalk_10105_3",
    "smalltalk_10105_4",
    "smalltalk_10105_5",
    "neglect_10105_1",
    "gacksung_10105_1",
    "formation_10105_1",
    "battleentry_10105_1",
    "battle_select_10105_1",
    "battle_endcommand_10105_1",
    "battle_enemy_break_10105_1",
    "battle_break_10105_1",
    "battle_kill_10105_1",
    "battle_dead_10105_1",
    "choice_success_p_10105_2",
    "choice_fail_n_10105_1",
    "battle_clear_10105_1",
    "battle_clear_ex_10105_1",
    "battle_defeat_10105_1"
   ]
  ]
 ],
 "10106": [
  [
   "Voice_Yisang_Wcorp_10106.json",
   [
    "get_10106_1",
    "lobby_morning_10106_1",
    "lobby_noon_10106_1",
    "lobby_night_10106_1",
    "smalltalk_10106_1",
    "smalltalk_10106_2",
    "smalltalk_10106_3",
    "smalltalk_10106_4",
    "smalltalk_10106_5",
    "neglect_10106_1",
    "gacksung_10106_1",
    "formation_10106_1",
    "battleentry_10106_1",
    "battle_select_10106_1",
    "battle_endcommand_10106_1",
    "battle_enemy_break_10106_1",
    "battle_break_10106_1",
    "battle_kill_10106_1",
    "battle_dead_10106_1",
    "choice_success_p_10106_2",
    "choice_fail_n_10106_1",
    "battle_clear_10106_1",
    "battle_clear_ex_10106_1",
    "battle_defeat_10106_1"
   ]
  ]
 ],
 "10107": [
  [
   "Voice_Yisang_Starb_10107.json",
   [
    "get_10107_1",
    "lobby_morning_10107_1",
    "lobby_noon_10107_1",
    "lobby_night_10107_1",
    "smalltalk_10107_1",
    "smalltalk_10107_2",
    "smalltalk_10107_3",
    "smalltalk_10107_4",
    "smalltalk_10107_5",
    "neglect_10107_1",
    "gacksung_10107_1",
    "formation_10107_1",
    "battleentry_10107_1",
    "battle_select_10107_1",
    "battle_endcommand_10107_1",
    "battle_enemy_break_10107_1",
    "battle_break_10107_1",
    "battle_kill_10107_1",
    "battle_dead_10107_1",
    "choice_success_p_10107_2",
    "choice_fail_n_10107_1",
    "battle_clear_10107_1",
    "battle_clear_ex_10107_1",
    "battle_defeat_10107_1"
   ]
  ]
 ],
 "10108": [
  [
   "Voice_Yisang_Dieci_10108.json",
   [
    "get_10108_1",
    "lobby_morning_10108_1",
    "lobby_noon_10108_1",
    "lobby_night_10108_1",
    "smalltalk_10108_1",
    "smalltalk_10108_2",
    "smalltalk_10108_3",
    "smalltalk_10108_4",
    "smalltalk_10108_5",
    "neglect_10108_1",
    "gacksung_10108_1",
    "formation_10108_1",
    "battleentry_10108_1",
    "battle_select_10108_1",
    "battle_endcommand_10108_1",
    "battle_enemy_break_10108_1",
    "battle_break_10108_1",
    "battle_kill_10108_1",
    "battle_dead_10108_1",
    "choice_success_p_10108_2",
    "choice_fail_n_10108_1",
    "battle_clear_10108_1",
    "battle_clear_ex_10108_1",
    "battle_defeat_10108_1"
   ]
  ]
 ],
 "10109": [
  [
   "Voice_Yisang_Rings_10109.json",
   [
    "get_10109_1",
    "lobby_morning_10109_1",
    "lobby_noon_10109_1",
    "lobby_night_10109_1",
    "smalltalk_10109_1",
    "smalltalk_10109_2",
    "smalltalk_10109_3",
    "smalltalk_10109_4",
    "smalltalk_10109_5",
    "neglect_10109_1",
    "gacksung_10109_1",
    "formation_10109_1",
    "battleentry_10109_1",
    "battle_select_10109_1",
    "battle_endcommand_10109_1",
    "battle_enemy_break_10109_1",
    "battle_break_10109_1",
    "battle_kill_10109_1",
    "battle_dead_10109_1",
    "choice_success_p_10109_2",
    "choice_fail_n_10109_1",
    "battle_clear_10109_1",
    "battle_clear_ex_10109_1",
    "battle_defeat_10109_1"
   ]
  ]
 ],
 "10110": [
  [
   "Voice_Yisang_Funeral_10110.json",
   [
    "get_10110_1",
    "lobby_morning_10110_1",
    "lobby_noon_10110_1",
    "lobby_night_10110_1",
    "smalltalk_10110_1",
    "smalltalk_10110_2",
    "smalltalk_10110_3",
    "smalltalk_10110_4",
    "smalltalk_10110_5",
    "neglect_10110_1",
    "gacksung_10110_1",
    "formation_10110_1",
    "battleentry_10110_1",
    "battle_select_10110_1",
    "battle_endcommand_10110_1",
    "battle_enemy_break_10110_1",
    "battle_break_10110_1",
    "battle_kill_10110_1",
    "battle_dead_10110_1",
    "choice_success_p_10110_2",
    "choice_fail_n_10110_1",
    "battle_clear_10110_1",
    "battle_clear_ex_10110_1",
    "battle_defeat_10110_1"
   ]
  ]
 ],
 "10111": [
  [
   "Voice_Yisang_LCE_10111.json",
   [
    "get_10111_1",
    "lobby_morning_10111_1",
    "lobby_noon_10111_1",
    "lobby_night_10111_1",
    "smalltalk_10111_1",
    "smalltalk_10111_2",
    "smalltalk_10111_3",
    "smalltalk_10111_4",
    "smalltalk_10111_5",
    "neglect_10111_1",
    "gacksung_10111_1",
    "formation_10111_1",
    "battleentry_10111_1",
    "battle_select_10111_1",
    "battle_endcommand_10111_1",
    "battle_enemy_break_10111_1",
    "battle_break_10111_1",
    "battle_kill_10111_1",
    "battle_dead_10111_1",
    "choice_success_p_10111_2",
    "choice_fail_n_10111_1",
    "battle_clear_10111_1",
    "battle_clear_ex_10111_1",
    "battle_defeat_10111_1"
   ]
  ]
 ],
 "10112": [
  [
   "Voice_Yisang_LiuAssoc_10112.json",
   [
    "get_10112_1",
    "lobby_morning_10112_1",
    "lobby_noon_10112_1",
    "lobby_night_10112_1",
    "smalltalk_10112_1",
    "smalltalk_10112_2",
    "smalltalk_10112_3",
    "smalltalk_10112_4",
    "smalltalk_10112_5",
    "neglect_10112_1",
    "gacksung_10112_1",
    "formation_10112_1",
    "battleentry_10112_1",
    "battle_select_10112_1",
    "battle_endcommand_10112_1",
    "battle_enemy_break_10112_1",
    "battle_break_10112_1",
    "battle_kill_10112_1",
    "battle_dead_10112_1",
    "choice_success_p_10112_2",
    "choice_fail_n_10112_1",
    "battle_clear_10112_1",
    "battle_clear_ex_10112_1",
    "battle_defeat_10112_1"
   ]
  ]
 ],
 "10113": [
  [
   "Voice_Yisang_NEGO_10113.json",
   [
    "get_10113_1",
    "lobby_morning_10113_1",
    "lobby_noon_10113_1",
    "lobby_night_10113_1",
    "smalltalk_10113_1",
    "smalltalk_10113_2",
    "smalltalk_10113_3",
    "smalltalk_10113_4",
    "smalltalk_10113_5",
    "neglect_10113_1",
    "gacksung_10113_1",
    "formation_10113_1",
    "battleentry_10113_1",
    "battle_select_10113_1",
    "battle_endcommand_10113_1",
    "battle_enemy_break_10113_1",
    "battle_break_10113_1",
    "battle_kill_10113_1",
    "battle_dead_10113_1",
    "choice_success_p_10113_2",
    "choice_fail_n_10113_1",
    "battle_clear_10113_1",
    "battle_clear_ex_10113_1",
    "battle_defeat_10113_1"
   ]
  ]
 ],
 "10114": [
  [
   "Voice_Yisang_Blackwater_10114.json",
   [
    "get_10114_1",
    "lobby_morning_10114_1",
    "lobby_noon_10114_1",
    "lobby_night_10114_1",
    "smalltalk_10114_1",
    "smalltalk_10114_2",
    "smalltalk_10114_3",
    "smalltalk_10114_4",
    "smalltalk_10114_5",
    "neglect_10114_1",
    "gacksung_10114_1",
    "formation_10114_1",
    "battleentry_10114_1",
    "battle_select_10114_1",
    "battle_endcommand_10114_1",
    "battle_enemy_break_10114_1",
    "battle_break_10114_1",
    "battle_kill_10114_1",
    "battle_dead_10114_1",
    "choice_success_p_10114_2",
    "choice_fail_n_10114_1",
    "battle_clear_10114_1",
    "battle_clear_ex_10114_1",
    "battle_defeat_10114_1"
   ]
  ]
 ],
 "10115": [
  [
   "Voice_Yisang_KumoIndex_10115.json",
   [
    "get_10115_1",
    "lobby_morning_10115_1",
    "lobby_noon_10115_1",
    "lobby_night_10115_1",
    "smalltalk_10115_1",
    "smalltalk_10115_2",
    "smalltalk_10115_3",
    "smalltalk_10115_4",
    "smalltalk_10115_5",
    "neglect_10115_1",
    "gacksung_10115_1",
    "formation_10115_1",
    "battleentry_10115_1",
    "battle_select_10115_1",
    "battle_endcommand_10115_1",
    "battle_enemy_break_10115_1",
    "battle_break_10115_1",
    "battle_kill_10115_1",
    "battle_dead_10115_1",
    "choice_success_p_10115_2",
    "choice_fail_n_10115_1",
    "battle_clear_10115_1",
    "battle_clear_ex_10115_1",
    "battle_defeat_10115_1"
   ]
  ]
 ],
 "10116": [
  [
   "Voice_Yisang_LCEJigen_10116.json",
   [
    "get_10116_1",
    "lobby_morning_10116_1",
    "lobby_noon_10116_1",
    "lobby_night_10116_1",
    "smalltalk_10116_1",
    "smalltalk_10116_2",
    "smalltalk_10116_3",
    "smalltalk_10116_4",
    "smalltalk_10116_5",
    "neglect_10116_1",
    "gacksung_10116_1",
    "formation_10116_1",
    "battleentry_10116_1",
    "battle_select_10116_1",
    "battle_endcommand_10116_1",
    "battle_enemy_break_10116_1",
    "battle_break_10116_1",
    "battle_kill_10116_1",
    "battle_dead_10116_1",
    "choice_success_p_10116_2",
    "choice_fail_n_10116_1",
    "battle_clear_10116_1",
    "battle_clear_ex_10116_1",
    "battle_defeat_10116_1"
   ]
  ]
 ],
 "10117": [
  [
   "Voice_Yisang_Contem_10117.json",
   [
    "get_10117_1",
    "lobby_morning_10117_1",
    "lobby_noon_10117_1",
    "lobby_night_10117_1",
    "smalltalk_10117_1",
    "smalltalk_10117_2",
    "smalltalk_10117_3",
    "smalltalk_10117_4",
    "smalltalk_10117_5",
    "neglect_10117_1",
    "gacksung_10117_1",
    "formation_10117_1",
    "battleentry_10117_1",
    "battle_select_10117_1",
    "battle_endcommand_10117_1",
    "battle_enemy_break_10117_1",
    "battle_break_10117_1",
    "battle_kill_10117_1",
    "battle_dead_10117_1",
    "choice_success_p_10117_2",
    "choice_fail_n_10117_1",
    "battle_clear_10117_1",
    "battle_clear_ex_10117_1",
    "battle_defeat_10117_1"
   ]
  ]
 ],
 "10201": [
  [
   "Voice_Faust_LCB_10201.json",
   [
    "get_10201_1",
    "lobby_morning_10201_1",
    "lobby_noon_10201_1",
    "lobby_night_10201_1",
    "smalltalk_10201_1",
    "smalltalk_10201_2",
    "smalltalk_10201_3",
    "neglect_10201_1",
    "formation_10201_1",
    "battleentry_10201_1",
    "battle_select_10201_1",
    "battle_endcommand_10201_1",
    "battle_enemy_break_10201_1",
    "battle_break_10201_1",
    "battle_kill_10201_1",
    "battle_allydead_10201_1",
    "choice_success_p_10201_1",
    "choice_fail_n_10201_1",
    "battle_clear_10201_1",
    "battle_clear_ex_10201_1",
    "battle_defeat_10201_1"
   ]
  ]
 ],
 "10202": [
  [
   "Voice_Faust_WCorp6_10202.json",
   [
    "get_10202_1",
    "lobby_morning_10202_1",
    "lobby_noon_10202_1",
    "lobby_night_10202_1",
    "smalltalk_10202_1",
    "smalltalk_10202_2",
    "smalltalk_10202_3",
    "smalltalk_10202_4",
    "smalltalk_10202_5",
    "neglect_10202_1",
    "gacksung_10202_1",
    "formation_10202_1",
    "battleentry_10202_1",
    "battle_select_10202_1",
    "battle_endcommand_10202_1",
    "battle_enemy_break_10202_1",
    "battle_break_10202_1",
    "battle_kill_10202_1",
    "battle_allydead_10202_1",
    "choice_success_p_10202_1",
    "choice_fail_n_10202_1",
    "battle_clear_10202_1",
    "battle_clear_ex_10202_1",
    "battle_defeat_10202_1"
   ]
  ]
 ],
 "10203": [
  [
   "Voice_Faust_Yuri_10203.json",
   [
    "get_10203_1",
    "lobby_morning_10203_1",
    "lobby_noon_10203_1",
    "lobby_night_10203_1",
    "smalltalk_10203_1",
    "smalltalk_10203_2",
    "smalltalk_10203_3",
    "smalltalk_10203_4",
    "smalltalk_10203_5",
    "neglect_10203_1",
    "gacksung_10203_1",
    "formation_10203_1",
    "battleentry_10203_1",
    "battle_select_10203_1",
    "battle_endcommand_10203_1",
    "battle_enemy_break_10203_1",
    "battle_break_10203_1",
    "battle_kill_10203_1",
    "battle_allydead_10203_1",
    "choice_success_p_10203_1",
    "choice_fail_n_10203_1",
    "battle_clear_10203_1",
    "battle_clear_ex_10203_1",
    "battle_defeat_10203_1"
   ]
  ]
 ],
 "10204": [
  [
   "Voice_Faust_Ncorp_10204.json",
   [
    "get_10204_1",
    "lobby_morning_10204_1",
    "lobby_noon_10204_1",
    "lobby_night_10204_1",
    "smalltalk_10204_1",
    "smalltalk_10204_2",
    "smalltalk_10204_3",
    "smalltalk_10204_4",
    "smalltalk_10204_5",
    "neglect_10204_1",
    "gacksung_10204_1",
    "formation_10204_1",
    "battleentry_10204_1",
    "battle_select_10204_1",
    "battle_endcommand_10204_1",
    "battle_enemy_break_10204_1",
    "battle_break_10204_1",
    "battle_kill_10204_1",
    "battle_dead_10204_1",
    "choice_success_p_10204_2",
    "choice_fail_n_10204_1",
    "battle_clear_10204_1",
    "battle_clear_ex_10204_1",
    "battle_defeat_10204_1"
   ]
  ]
 ],
 "10205": [
  [
   "Voice_Faust_Zwei_10205.json",
   [
    "get_10205_1",
    "lobby_morning_10205_1",
    "lobby_noon_10205_1",
    "lobby_night_10205_1",
    "smalltalk_10205_1",
    "smalltalk_10205_2",
    "smalltalk_10205_3",
    "smalltalk_10205_4",
    "smalltalk_10205_5",
    "neglect_10205_1",
    "gacksung_10205_1",
    "formation_10205_1",
    "battleentry_10205_1",
    "battle_select_10205_1",
    "battle_endcommand_10205_1",
    "battle_enemy_break_10205_1",
    "battle_break_10205_1",
    "battle_kill_10205_1",
    "battle_dead_10205_1",
    "choice_success_p_10205_2",
    "choice_fail_n_10205_1",
    "battle_clear_10205_1",
    "battle_clear_ex_10205_1",
    "battle_defeat_10205_1"
   ]
  ]
 ],
 "10206": [
  [
   "Voice_Faust_Seven_10206.json",
   [
    "get_10206_1",
    "lobby_morning_10206_1",
    "lobby_noon_10206_1",
    "lobby_night_10206_1",
    "smalltalk_10206_1",
    "smalltalk_10206_2",
    "smalltalk_10206_3",
    "smalltalk_10206_4",
    "smalltalk_10206_5",
    "neglect_10206_1",
    "gacksung_10206_1",
    "formation_10206_1",
    "battleentry_10206_1",
    "battle_select_10206_1",
    "battle_endcommand_10206_1",
    "battle_enemy_break_10206_1",
    "battle_break_10206_1",
    "battle_kill_10206_1",
    "battle_dead_10206_1",
    "choice_success_p_10206_2",
    "choice_fail_n_10206_1",
    "battle_clear_10206_1",
    "battle_clear_ex_10206_1",
    "battle_defeat_10206_1"
   ]
  ]
 ],
 "10207": [
  [
   "Voice_Faust_LEGO_10207.json",
   [
    "get_10207_1",
    "lobby_morning_10207_1",
    "lobby_noon_10207_1",
    "lobby_night_10207_1",
    "smalltalk_10207_1",
    "smalltalk_10207_2",
    "smalltalk_10207_3",
    "smalltalk_10207_4",
    "smalltalk_10207_5",
    "neglect_10207_1",
    "gacksung_10207_1",
    "formation_10207_1",
    "battleentry_10207_1",
    "battle_select_10207_1",
    "battle_endcommand_10207_1",
    "battle_enemy_break_10207_1",
    "battle_break_10207_1",
    "battle_kill_10207_1",
    "battle_dead_10207_1",
    "choice_success_p_10207_2",
    "choice_fail_n_10207_1",
    "battle_clear_10207_1",
    "battle_clear_ex_10207_1",
    "battle_defeat_10207_1"
   ]
  ]
 ],
 "10208": [
  [
   "Voice_Faust_SwordGroup_10208.json",
   [
    "get_10208_1",
    "lobby_morning_10208_1",
    "lobby_noon_10208_1",
    "lobby_night_10208_1",
    "smalltalk_10208_1",
    "smalltalk_10208_2",
    "smalltalk_10208_3",
    "smalltalk_10208_4",
    "smalltalk_10208_5",
    "neglect_10208_1",
    "gacksung_10208_1",
    "formation_10208_1",
    "battleentry_10208_1",
    "battle_select_10208_1",
    "battle_endcommand_10208_1",
    "battle_enemy_break_10208_1",
    "battle_break_10208_1",
    "battle_kill_10208_1",
    "battle_dead_10208_1",
    "choice_success_p_10208_2",
    "choice_fail_n_10208_1",
    "battle_clear_10208_1",
    "battle_clear_ex_10208_1",
    "battle_defeat_10208_1"
   ]
  ]
 ],
 "10209": [
  [
   "Voice_Faust_Butler_10209.json",
   [
    "get_10209_1",
    "lobby_morning_10209_1",
    "lobby_noon_10209_1",
    "lobby_night_10209_1",
    "smalltalk_10209_1",
    "smalltalk_10209_2",
    "smalltalk_10209_3",
    "smalltalk_10209_4",
    "smalltalk_10209_5",
    "neglect_10209_1",
    "gacksung_10209_1",
    "formation_10209_1",
    "battleentry_10209_1",
    "battle_select_10209_1",
    "battle_endcommand_10209_1",
    "battle_enemy_break_10209_1",
    "battle_break_10209_1",
    "battle_kill_10209_1",
    "battle_dead_10209_1",
    "choice_success_p_10209_2",
    "choice_fail_n_10209_1",
    "battle_clear_10209_1",
    "battle_clear_ex_10209_1",
    "battle_defeat_10209_1"
   ]
  ]
 ],
 "10210": [
  [
   "Voice_Faust_Meca_10210.json",
   [
    "get_10210_1",
    "lobby_morning_10210_1",
    "lobby_noon_10210_1",
    "lobby_night_10210_1",
    "smalltalk_10210_1",
    "smalltalk_10210_2",
    "smalltalk_10210_3",
    "smalltalk_10210_4",
    "smalltalk_10210_5",
    "neglect_10210_1",
    "gacksung_10210_1",
    "formation_10210_1",
    "battleentry_10210_1",
    "battle_select_10210_1",
    "battle_endcommand_10210_1",
    "battle_enemy_break_10210_1",
    "battle_break_10210_1",
    "battle_kill_10210_1",
    "battle_dead_10210_1",
    "choice_success_p_10210_2",
    "choice_fail_n_10210_1",
    "battle_clear_10210_1",
    "battle_clear_ex_10210_1",
    "battle_defeat_10210_1"
   ]
  ]
 ],
 "10211": [
  [
   "Voice_Faust_LCE_10211.json",
   [
    "get_10211_1",
    "lobby_morning_10211_1",
    "lobby_noon_10211_1",
    "lobby_night_10211_1",
    "smalltalk_10211_1",
    "smalltalk_10211_2",
    "smalltalk_10211_3",
    "smalltalk_10211_4",
    "smalltalk_10211_5",
    "neglect_10211_1",
    "gacksung_10211_1",
    "formation_10211_1",
    "battleentry_10211_1",
    "battle_select_10211_1",
    "battle_endcommand_10211_1",
    "battle_enemy_break_10211_1",
    "battle_break_10211_1",
    "battle_kill_10211_1",
    "battle_dead_10211_1",
    "choice_success_p_10211_2",
    "choice_fail_n_10211_1",
    "battle_clear_10211_1",
    "battle_clear_ex_10211_1",
    "battle_defeat_10211_1"
   ]
  ]
 ],
 "10212": [
  [
   "Voice_Faust_Blackwater_10212.json",
   [
    "get_10212_1",
    "lobby_morning_10212_1",
    "lobby_noon_10212_1",
    "lobby_night_10212_1",
    "smalltalk_10212_1",
    "smalltalk_10212_2",
    "smalltalk_10212_3",
    "smalltalk_10212_4",
    "smalltalk_10212_5",
    "neglect_10212_1",
    "gacksung_10212_1",
    "formation_10212_1",
    "battleentry_10212_1",
    "battle_select_10212_1",
    "battle_endcommand_10212_1",
    "battle_enemy_break_10212_1",
    "battle_break_10212_1",
    "battle_kill_10212_1",
    "battle_dead_10212_1",
    "choice_success_p_10212_2",
    "choice_fail_n_10212_1",
    "battle_clear_10212_1",
    "battle_clear_ex_10212_1",
    "battle_defeat_10212_1"
   ]
  ]
 ],
 "10213": [
  [
   "Voice_Faust_ShiAsso2_10213.json",
   [
    "get_10213_1",
    "lobby_morning_10213_1",
    "lobby_noon_10213_1",
    "lobby_night_10213_1",
    "smalltalk_10213_1",
    "smalltalk_10213_2",
    "smalltalk_10213_3",
    "smalltalk_10213_4",
    "smalltalk_10213_5",
    "neglect_10213_1",
    "gacksung_10213_1",
    "formation_10213_1",
    "battleentry_10213_1",
    "battle_select_10213_1",
    "battle_select_10213_2",
    "battle_endcommand_10213_1",
    "battle_enemy_break_10213_1",
    "battle_break_10213_1",
    "battle_kill_10213_1",
    "battle_dead_10213_1",
    "choice_success_p_10213_2",
    "choice_fail_n_10213_1",
    "battle_clear_10213_1",
    "battle_clear_ex_10213_1",
    "battle_defeat_10213_1"
   ]
  ]
 ],
 "10214": [
  [
   "Voice_Faust_Index_10214.json",
   [
    "get_10214_1",
    "lobby_morning_10214_1",
    "lobby_noon_10214_1",
    "lobby_night_10214_1",
    "smalltalk_10214_1",
    "smalltalk_10214_2",
    "smalltalk_10214_3",
    "smalltalk_10214_4",
    "smalltalk_10214_5",
    "neglect_10214_1",
    "gacksung_10214_1",
    "formation_10214_1",
    "battleentry_10214_1",
    "battle_select_10214_1",
    "battle_endcommand_10214_1",
    "battle_enemy_break_10214_1",
    "battle_break_10214_1",
    "battle_kill_10214_1",
    "battle_dead_10214_1",
    "choice_success_p_10214_2",
    "choice_fail_n_10214_1",
    "battle_clear_10214_1",
    "battle_clear_ex_10214_1",
    "battle_defeat_10214_1"
   ]
  ]
 ],
 "10215": [
  [
   "Voice_Faust_KumoRings_10215.json",
   [
    "get_10215_1",
    "lobby_morning_10215_1",
    "lobby_noon_10215_1",
    "lobby_night_10215_1",
    "smalltalk_10215_1",
    "smalltalk_10215_2",
    "smalltalk_10215_3",
    "smalltalk_10215_4",
    "smalltalk_10215_5",
    "neglect_10215_1",
    "gacksung_10215_1",
    "formation_10215_1",
    "battleentry_10215_1",
    "battle_select_10215_1",
    "battle_endcommand_10215_1",
    "battle_enemy_break_10215_1",
    "battle_break_10215_1",
    "battle_kill_10215_1",
    "battle_dead_10215_1",
    "choice_success_p_10215_2",
    "choice_fail_n_10215_1",
    "battle_clear_10215_1",
    "battle_clear_ex_10215_1",
    "battle_defeat_10215_1"
   ]
  ]
 ],
 "10216": [
  [
   "Voice_Faust_Dawn_10216.json",
   [
    "get_10216_1",
    "lobby_morning_10216_1",
    "lobby_noon_10216_1",
    "lobby_night_10216_1",
    "smalltalk_10216_1",
    "smalltalk_10216_2",
    "smalltalk_10216_3",
    "smalltalk_10216_4",
    "smalltalk_10216_5",
    "neglect_10216_1",
    "gacksung_10216_1",
    "formation_10216_1",
    "battleentry_10216_1",
    "battle_select_10216_1",
    "battle_endcommand_10216_1",
    "battle_enemy_break_10216_1",
    "battle_break_10216_1",
    "battle_kill_10216_1",
    "battle_dead_10216_1",
    "choice_success_p_10216_2",
    "choice_fail_n_10216_1",
    "battle_clear_10216_1",
    "battle_clear_ex_10216_1",
    "battle_defeat_10216_1"
   ]
  ]
 ],
 "10301": [
  [
   "Voice_Donquixote_LCB_10301.json",
   [
    "get_10301_1",
    "lobby_morning_10301_1",
    "lobby_noon_10301_1",
    "lobby_night_10301_1",
    "smalltalk_10301_1",
    "smalltalk_10301_2",
    "smalltalk_10301_3",
    "neglect_10301_1",
    "formation_10301_1",
    "battleentry_10301_1",
    "battle_select_10301_1",
    "battle_endcommand_10301_1",
    "battle_enemy_break_10301_1",
    "battle_break_10301_1",
    "battle_kill_10301_1",
    "battle_allydead_10301_1",
    "choice_success_p_10301_1",
    "choice_fail_n_10301_1",
    "battle_clear_10301_1",
    "battle_clear_ex_10301_1",
    "battle_defeat_10301_1"
   ]
  ]
 ],
 "10302": [
  [
   "Voice_Donquixote_WCorp5_10302.json",
   [
    "get_10302_1",
    "lobby_morning_10302_1",
    "lobby_noon_10302_1",
    "lobby_night_10302_1",
    "smalltalk_10302_1",
    "smalltalk_10302_2",
    "smalltalk_10302_3",
    "smalltalk_10302_4",
    "smalltalk_10302_5",
    "neglect_10302_1",
    "gacksung_10302_1",
    "formation_10302_1",
    "battleentry_10302_1",
    "battle_select_10302_1",
    "battle_endcommand_10302_1",
    "battle_enemy_break_10302_1",
    "battle_break_10302_1",
    "battle_kill_10302_1",
    "battle_allydead_10302_1",
    "choice_success_p_10302_1",
    "choice_fail_n_10302_1",
    "battle_clear_10302_1",
    "battle_clear_ex_10302_1",
    "battle_defeat_10302_1"
   ]
  ]
 ],
 "10303": [
  [
   "Voice_Donquixote_Shi_10303.json",
   [
    "get_10303_1",
    "lobby_morning_10303_1",
    "lobby_noon_10303_1",
    "lobby_night_10303_1",
    "smalltalk_10303_1",
    "smalltalk_10303_2",
    "smalltalk_10303_3",
    "smalltalk_10303_4",
    "smalltalk_10303_5",
    "neglect_10303_1",
    "gacksung_10303_1",
    "formation_10303_1",
    "battleentry_10303_1",
    "battle_select_10303_1",
    "battle_endcommand_10303_1",
    "battle_enemy_break_10303_1",
    "battle_break_10303_1",
    "battle_kill_10303_1",
    "battle_allydead_10303_1",
    "choice_success_p_10303_1",
    "choice_fail_n_10303_1",
    "battle_clear_10303_1",
    "battle_clear_ex_10303_1",
    "battle_defeat_10303_1"
   ]
  ]
 ],
 "10304": [
  [
   "Voice_Donquixote_Ncorp_10304.json",
   [
    "get_10304_1",
    "lobby_morning_10304_1",
    "lobby_noon_10304_1",
    "lobby_night_10304_1",
    "smalltalk_10304_1",
    "smalltalk_10304_2",
    "smalltalk_10304_3",
    "smalltalk_10304_4",
    "smalltalk_10304_5",
    "neglect_10304_1",
    "gacksung_10304_1",
    "formation_10304_1",
    "battleentry_10304_1",
    "battle_select_10304_1",
    "battle_endcommand_10304_1",
    "battle_enemy_break_10304_1",
    "battle_break_10304_1",
    "battle_kill_10304_1",
    "battle_dead_10304_1",
    "choice_success_p_10304_1",
    "choice_fail_n_10304_1",
    "battle_clear_10304_1",
    "battle_clear_ex_10304_1",
    "battle_defeat_10304_1"
   ]
  ]
 ],
 "10305": [
  [
   "Voice_Donquixote_Cinq_10305.json",
   [
    "get_10305_1",
    "lobby_morning_10305_1",
    "lobby_noon_10305_1",
    "lobby_night_10305_1",
    "smalltalk_10305_1",
    "smalltalk_10305_2",
    "smalltalk_10305_3",
    "smalltalk_10305_4",
    "smalltalk_10305_5",
    "neglect_10305_1",
    "gacksung_10305_1",
    "formation_10305_1",
    "battleentry_10305_1",
    "battle_select_10305_1",
    "battle_endcommand_10305_1",
    "battle_enemy_break_10305_1",
    "battle_break_10305_1",
    "battle_kill_10305_1",
    "battle_dead_10305_1",
    "choice_success_p_10305_2",
    "choice_fail_n_10305_1",
    "battle_clear_10305_1",
    "battle_clear_ex_10305_1",
    "battle_defeat_10305_1"
   ]
  ]
 ],
 "10306": [
  [
   "Voice_Donquixote_MiddleFinger_10306.json",
   [
    "get_10306_1",
    "lobby_morning_10306_1",
    "lobby_noon_10306_1",
    "lobby_night_10306_1",
    "smalltalk_10306_1",
    "smalltalk_10306_2",
    "smalltalk_10306_3",
    "smalltalk_10306_4",
    "smalltalk_10306_5",
    "neglect_10306_1",
    "gacksung_10306_1",
    "formation_10306_1",
    "battleentry_10306_1",
    "battle_select_10306_1",
    "battle_endcommand_10306_1",
    "battle_enemy_break_10306_1",
    "battle_break_10306_1",
    "battle_kill_10306_1",
    "battle_dead_10306_1",
    "choice_success_p_10306_2",
    "choice_fail_n_10306_1",
    "battle_clear_10306_1",
    "battle_clear_ex_10306_1",
    "battle_defeat_10306_1"
   ]
  ]
 ],
 "10307": [
  [
   "Voice_Donquixote_LEGO_10307.json",
   [
    "get_10307_1",
    "lobby_morning_10307_1",
    "lobby_noon_10307_1",
    "lobby_night_10307_1",
    "smalltalk_10307_1",
    "smalltalk_10307_2",
    "smalltalk_10307_3",
    "smalltalk_10307_4",
    "smalltalk_10307_5",
    "neglect_10307_1",
    "gacksung_10307_1",
    "formation_10307_1",
    "battleentry_10307_1",
    "battle_select_10307_1",
    "battle_endcommand_10307_1",
    "battle_enemy_break_10307_1",
    "battle_break_10307_1",
    "battle_kill_10307_1",
    "battle_dead_10307_1",
    "choice_success_p_10307_2",
    "choice_fail_n_10307_1",
    "battle_clear_10307_1",
    "battle_clear_ex_10307_1",
    "battle_defeat_10307_1"
   ]
  ]
 ],
 "10308": [
  [
   "Voice_Donquixote_SwordGroup_10308.json",
   [
    "get_10308_1",
    "lobby_morning_10308_1",
    "lobby_noon_10308_1",
    "lobby_night_10308_1",
    "smalltalk_10308_1",
    "smalltalk_10308_2",
    "smalltalk_10308_3",
    "smalltalk_10308_4",
    "smalltalk_10308_5",
    "neglect_10308_1",
    "gacksung_10308_1",
    "formation_10308_1",
    "battleentry_10308_1",
    "battle_select_10308_1",
    "battle_endcommand_10308_1",
    "battle_enemy_break_10308_1",
    "battle_break_10308_1",
    "battle_kill_10308_1",
    "battle_dead_10308_1",
    "choice_success_p_10308_2",
    "choice_fail_n_10308_1",
    "battle_clear_10308_1",
    "battle_clear_ex_10308_1",
    "battle_defeat_10308_1"
   ]
  ]
 ],
 "10309": [
  [
   "Voice_Donquixote_Tcorp_10309.json",
   [
    "get_10309_1",
    "lobby_morning_10309_1",
    "lobby_noon_10309_1",
    "lobby_night_10309_1",
    "smalltalk_10309_1",
    "smalltalk_10309_2",
    "smalltalk_10309_3",
    "smalltalk_10309_4",
    "smalltalk_10309_5",
    "neglect_10309_1",
    "gacksung_10309_1",
    "formation_10309_1",
    "battleentry_10309_1",
    "battle_select_10309_1",
    "battle_endcommand_10309_1",
    "battle_enemy_break_10309_1",
    "battle_break_10309_1",
    "battle_kill_10309_1",
    "battle_dead_10309_1",
    "choice_success_p_10309_2",
    "choice_fail_n_10309_1",
    "battle_clear_10309_1",
    "battle_clear_ex_10309_1",
    "battle_defeat_10309_1"
   ]
  ]
 ],
 "10310": [
  [
   "Voice_DonQuixote_Bloodfiend_10310.json",
   [
    "get_10310_1",
    "lobby_morning_10310_1",
    "lobby_noon_10310_1",
    "lobby_night_10310_1",
    "smalltalk_10310_1",
    "smalltalk_10310_2",
    "smalltalk_10310_3",
    "smalltalk_10310_4",
    "smalltalk_10310_5",
    "neglect_10310_1",
    "gacksung_10310_1",
    "formation_10310_1",
    "battleentry_10310_1",
    "battle_select_10310_1",
    "battle_endcommand_10310_1",
    "battle_enemy_break_10310_1",
    "battle_break_10310_1",
    "battle_kill_10310_1",
    "battle_dead_10310_1",
    "choice_success_p_10310_2",
    "choice_fail_n_10310_1",
    "battle_clear_10310_1",
    "battle_clear_ex_10310_1",
    "battle_defeat_10310_1"
   ]
  ]
 ],
 "10311": [
  [
   "Voice_DonQuixote_CinqEast_10311.json",
   [
    "get_10311_1",
    "lobby_morning_10311_1",
    "lobby_noon_10311_1",
    "lobby_night_10311_1",
    "smalltalk_10311_1",
    "smalltalk_10311_2",
    "smalltalk_10311_3",
    "smalltalk_10311_4",
    "smalltalk_10311_5",
    "neglect_10311_1",
    "gacksung_10311_1",
    "formation_10311_1",
    "battleentry_10311_1",
    "battle_select_10311_1",
    "battle_endcommand_10311_1",
    "battle_enemy_break_10311_1",
    "battle_break_10311_1",
    "battle_kill_10311_1",
    "battle_dead_10311_1",
    "choice_success_p_10311_2",
    "choice_fail_n_10311_1",
    "battle_clear_10311_1",
    "battle_clear_ex_10311_1",
    "battle_defeat_10311_1"
   ]
  ]
 ],
 "10312": [
  [
   "Voice_DonQuixote_LEGOMagic_10312.json",
   [
    "get_10312_1",
    "lobby_morning_10312_1",
    "lobby_noon_10312_1",
    "lobby_night_10312_1",
    "smalltalk_10312_1",
    "smalltalk_10312_2",
    "smalltalk_10312_3",
    "smalltalk_10312_4",
    "smalltalk_10312_5",
    "neglect_10312_1",
    "gacksung_10312_1",
    "formation_10312_1",
    "battleentry_10312_1",
    "battle_select_10312_1",
    "battle_select_hysteric_10312_1",
    "battle_endcommand_10312_1",
    "battle_endcommand_hysteric_10312_1",
    "battle_enemy_break_10312_1",
    "battle_enemy_break_hysteric_10312_1",
    "battle_break_10312_1",
    "battle_break_hysteric_10312_1",
    "battle_kill_10312_1",
    "battle_kill_hysteric_10312_1",
    "battle_dead_10312_1",
    "battle_dead_hysteric_10312_1",
    "choice_success_p_10312_2",
    "choice_fail_n_10312_1",
    "battle_clear_10312_1",
    "battle_clear_ex_10312_1",
    "battle_defeat_10312_1"
   ]
  ]
 ],
 "10313": [
  [
   "Voice_DonQuixote_Heishou_10313.json",
   [
    "get_10313_1",
    "lobby_morning_10313_1",
    "lobby_noon_10313_1",
    "lobby_night_10313_1",
    "smalltalk_10313_1",
    "smalltalk_10313_2",
    "smalltalk_10313_3",
    "smalltalk_10313_4",
    "smalltalk_10313_5",
    "neglect_10313_1",
    "gacksung_10313_1",
    "formation_10313_1",
    "battleentry_10313_1",
    "battle_select_10313_1",
    "battle_endcommand_10313_1",
    "battle_enemy_break_10313_1",
    "battle_break_10313_1",
    "battle_kill_10313_1",
    "battle_dead_10313_1",
    "choice_success_p_10313_2",
    "choice_fail_n_10313_1",
    "battle_clear_10313_1",
    "battle_clear_ex_10313_1",
    "battle_defeat_10313_1"
   ]
  ]
 ],
 "10314": [
  [
   "Voice_DonQuixote_Index_10314.json",
   [
    "get_10314_1",
    "lobby_morning_10314_1",
    "lobby_noon_10314_1",
    "lobby_night_10314_1",
    "smalltalk_10314_1",
    "smalltalk_10314_2",
    "smalltalk_10314_3",
    "smalltalk_10314_4",
    "smalltalk_10314_5",
    "neglect_10314_1",
    "gacksung_10314_1",
    "formation_10314_1",
    "battleentry_10314_1",
    "battle_select_10314_1",
    "battle_endcommand_10314_1",
    "battle_enemy_break_10314_1",
    "battle_break_10314_1",
    "battle_kill_10314_1",
    "battle_dead_10314_1",
    "choice_success_p_10314_2",
    "choice_fail_n_10314_1",
    "battle_clear_10314_1",
    "battle_clear_ex_10314_1",
    "battle_defeat_10314_1"
   ]
  ]
 ],
 "10315": [
  [
   "Voice_DonQuixote_Contem_10315.json",
   [
    "get_10315_1",
    "lobby_morning_10315_1",
    "lobby_noon_10315_1",
    "lobby_night_10315_1",
    "smalltalk_10315_1",
    "smalltalk_10315_2",
    "smalltalk_10315_3",
    "smalltalk_10315_4",
    "smalltalk_10315_5",
    "neglect_10315_1",
    "gacksung_10315_1",
    "formation_10315_1",
    "battleentry_10315_1",
    "battle_select_10315_1",
    "battle_endcommand_10315_1",
    "battle_enemy_break_10315_1",
    "battle_break_10315_1",
    "battle_kill_10315_1",
    "battle_dead_10315_1",
    "choice_success_p_10315_2",
    "choice_fail_n_10315_1",
    "battle_clear_10315_1",
    "battle_clear_ex_10315_1",
    "battle_defeat_10315_1"
   ]
  ]
 ],
 "10316": [
  [
   "Voice_DonQuixote_Wedge_10316.json",
   [
    "get_10316_1",
    "lobby_morning_10316_1",
    "lobby_noon_10316_1",
    "lobby_night_10316_1",
    "smalltalk_10316_1",
    "smalltalk_10316_2",
    "smalltalk_10316_3",
    "smalltalk_10316_4",
    "smalltalk_10316_5",
    "neglect_10316_1",
    "gacksung_10316_1",
    "formation_10316_1",
    "battleentry_10316_1",
    "battle_select_10316_1",
    "battle_endcommand_10316_1",
    "battle_enemy_break_10316_1",
    "battle_break_10316_1",
    "battle_kill_10316_1",
    "battle_dead_10316_1",
    "choice_success_p_10316_2",
    "choice_fail_n_10316_1",
    "battle_clear_10316_1",
    "battle_clear_ex_10316_1",
    "battle_defeat_10316_1"
   ]
  ]
 ],
 "10401": [
  [
   "Voice_Ryoshu_LCB_10401.json",
   [
    "get_10401_1",
    "lobby_morning_10401_1",
    "lobby_noon_10401_1",
    "lobby_night_10401_1",
    "smalltalk_10401_1",
    "smalltalk_10401_2",
    "smalltalk_10401_3",
    "neglect_10401_1",
    "formation_10401_1",
    "battleentry_10401_1",
    "battle_select_10401_1",
    "battle_endcommand_10401_1",
    "battle_enemy_break_10401_1",
    "battle_break_10401_1",
    "battle_kill_10401_1",
    "battle_allydead_10401_1",
    "choice_success_p_10401_2",
    "choice_fail_n_10401_1",
    "battle_clear_10401_1",
    "battle_clear_ex_10401_1",
    "battle_defeat_10401_1"
   ]
  ]
 ],
 "10402": [
  [
   "Voice_Ryoshu_Seven6_10402.json",
   [
    "get_10402_1",
    "lobby_morning_10402_1",
    "lobby_noon_10402_1",
    "lobby_night_10402_1",
    "smalltalk_10402_1",
    "smalltalk_10402_2",
    "smalltalk_10402_3",
    "smalltalk_10402_4",
    "smalltalk_10402_5",
    "neglect_10402_1",
    "gacksung_10402_1",
    "formation_10402_1",
    "battleentry_10402_1",
    "battle_select_10402_1",
    "battle_endcommand_10402_1",
    "battle_enemy_break_10402_1",
    "battle_break_10402_1",
    "battle_kill_10402_1",
    "battle_allydead_10402_1",
    "choice_success_p_10402_2",
    "choice_fail_n_10402_1",
    "battle_clear_10402_1",
    "battle_clear_ex_10402_1",
    "battle_defeat_10402_1"
   ]
  ]
 ],
 "10403": [
  [
   "Voice_Ryoshu_Kurokumo_10403.json",
   [
    "get_10403_1",
    "lobby_morning_10403_1",
    "lobby_noon_10403_1",
    "lobby_night_10403_1",
    "smalltalk_10403_1",
    "smalltalk_10403_2",
    "smalltalk_10403_3",
    "smalltalk_10403_4",
    "smalltalk_10403_5",
    "neglect_10403_1",
    "gacksung_10403_1",
    "formation_10403_1",
    "battleentry_10403_1",
    "battle_select_10403_1",
    "battle_endcommand_10403_1",
    "battle_enemy_break_10403_1",
    "battle_break_10403_1",
    "battle_kill_10403_1",
    "battle_allydead_10403_1",
    "choice_success_p_10403_1",
    "choice_fail_n_10403_1",
    "battle_clear_10403_1",
    "battle_clear_ex_10403_1",
    "battle_defeat_10403_1"
   ]
  ]
 ],
 "10404": [
  [
   "Voice_Ryoshu_23GuCooker_10404.json",
   [
    "get_10404_1",
    "lobby_morning_10404_1",
    "lobby_noon_10404_1",
    "lobby_night_10404_1",
    "smalltalk_10404_1",
    "smalltalk_10404_2",
    "smalltalk_10404_3",
    "smalltalk_10404_4",
    "smalltalk_10404_5",
    "neglect_10404_1",
    "gacksung_10404_1",
    "formation_10404_1",
    "battleentry_10404_1",
    "battle_select_10404_1",
    "battle_endcommand_10404_1",
    "battle_enemy_break_10404_1",
    "battle_break_10404_1",
    "battle_kill_10404_1",
    "battle_dead_10404_1",
    "choice_success_p_10404_1",
    "choice_fail_n_10404_1",
    "battle_clear_10404_1",
    "battle_clear_ex_10404_1",
    "battle_defeat_10404_1"
   ]
  ]
 ],
 "10405": [
  [
   "Voice_Ryoshu_Wcorp_10405.json",
   [
    "get_10405_1",
    "lobby_morning_10405_1",
    "lobby_noon_10405_1",
    "lobby_night_10405_1",
    "smalltalk_10405_1",
    "smalltalk_10405_2",
    "smalltalk_10405_3",
    "smalltalk_10405_4",
    "smalltalk_10405_5",
    "neglect_10405_1",
    "gacksung_10405_1",
    "formation_10405_1",
    "battleentry_10405_1",
    "battle_select_10405_1",
    "battle_endcommand_10405_1",
    "battle_enemy_break_10405_1",
    "battle_break_10405_1",
    "battle_kill_10405_1",
    "battle_dead_10405_1",
    "choice_success_p_10405_2",
    "choice_fail_n_10405_1",
    "battle_clear_10405_1",
    "battle_clear_ex_10405_1",
    "battle_defeat_10405_1"
   ]
  ]
 ],
 "10406": [
  [
   "Voice_Ryoshu_LCCB_10406.json",
   [
    "get_10406_1",
    "lobby_morning_10406_1",
    "lobby_noon_10406_1",
    "lobby_night_10406_1",
    "smalltalk_10406_1",
    "smalltalk_10406_2",
    "smalltalk_10406_3",
    "smalltalk_10406_4",
    "smalltalk_10406_5",
    "neglect_10406_1",
    "gacksung_10406_1",
    "formation_10406_1",
    "battleentry_10406_1",
    "battle_select_10406_1",
    "battle_endcommand_10406_1",
    "battle_enemy_break_10406_1",
    "battle_break_10406_1",
    "battle_kill_10406_1",
    "battle_dead_10406_1",
    "choice_success_p_10406_2",
    "choice_fail_n_10406_1",
    "battle_clear_10406_1",
    "battle_clear_ex_10406_1",
    "battle_defeat_10406_1"
   ]
  ]
 ],
 "10407": [
  [
   "Voice_Ryoshu_LiuAsso4_10407.json",
   [
    "get_10407_1",
    "lobby_morning_10407_1",
    "lobby_noon_10407_1",
    "lobby_night_10407_1",
    "smalltalk_10407_1",
    "smalltalk_10407_2",
    "smalltalk_10407_3",
    "smalltalk_10407_4",
    "smalltalk_10407_5",
    "neglect_10407_1",
    "gacksung_10407_1",
    "formation_10407_1",
    "battleentry_10407_1",
    "battle_select_10407_1",
    "battle_endcommand_10407_1",
    "battle_enemy_break_10407_1",
    "battle_break_10407_1",
    "battle_kill_10407_1",
    "battle_dead_10407_1",
    "choice_success_p_10407_2",
    "choice_fail_n_10407_1",
    "battle_clear_10407_1",
    "battle_clear_ex_10407_1",
    "battle_defeat_10407_1"
   ]
  ]
 ],
 "10408": [
  [
   "Voice_Ryoshu_Butler_10408.json",
   [
    "get_10408_1",
    "lobby_morning_10408_1",
    "lobby_noon_10408_1",
    "lobby_night_10408_1",
    "smalltalk_10408_1",
    "smalltalk_10408_2",
    "smalltalk_10408_3",
    "smalltalk_10408_4",
    "smalltalk_10408_5",
    "neglect_10408_1",
    "gacksung_10408_1",
    "formation_10408_1",
    "battleentry_10408_1",
    "battle_select_10408_1",
    "battle_endcommand_10408_1",
    "battle_enemy_break_10408_1",
    "battle_break_10408_1",
    "battle_kill_10408_1",
    "battle_dead_10408_1",
    "choice_success_p_10408_2",
    "choice_fail_n_10408_1",
    "battle_clear_10408_1",
    "battle_clear_ex_10408_1",
    "battle_defeat_10408_1"
   ]
  ]
 ],
 "10409": [
  [
   "Voice_Ryoshu_Yurodivy_10409.json",
   [
    "get_10409_1",
    "lobby_morning_10409_1",
    "lobby_noon_10409_1",
    "lobby_night_10409_1",
    "smalltalk_10409_1",
    "smalltalk_10409_2",
    "smalltalk_10409_3",
    "smalltalk_10409_4",
    "smalltalk_10409_5",
    "neglect_10409_1",
    "gacksung_10409_1",
    "formation_10409_1",
    "battleentry_10409_1",
    "battle_select_10409_1",
    "battle_endcommand_10409_1",
    "battle_enemy_break_10409_1",
    "battle_break_10409_1",
    "battle_kill_10409_1",
    "battle_dead_10409_1",
    "choice_success_p_10409_2",
    "choice_fail_n_10409_1",
    "battle_clear_10409_1",
    "battle_clear_ex_10409_1",
    "battle_defeat_10409_1"
   ]
  ]
 ],
 "10410": [
  [
   "Voice_Ryoshu_Spider_10410.json",
   [
    "get_10410_1",
    "lobby_morning_10410_1",
    "lobby_noon_10410_1",
    "lobby_night_10410_1",
    "smalltalk_10410_1",
    "smalltalk_10410_2",
    "smalltalk_10410_3",
    "smalltalk_10410_4",
    "smalltalk_10410_5",
    "neglect_10410_1",
    "gacksung_10410_1",
    "formation_10410_1",
    "battleentry_10410_1",
    "battleentry_10410_2",
    "battle_select_10410_1",
    "battle_endcommand_10410_1",
    "battle_enemy_break_10410_1",
    "battle_break_10410_1",
    "battle_break_10410_2",
    "battle_kill_10410_1",
    "battle_dead_10410_1",
    "choice_success_p_10410_2",
    "choice_fail_n_10410_1",
    "battle_clear_10410_1",
    "battle_clear_ex_10410_1",
    "battle_defeat_10410_1"
   ]
  ]
 ],
 "10411": [
  [
   "Voice_Ryoshu_Blackwater_10411.json",
   [
    "get_10411_1",
    "lobby_morning_10411_1",
    "lobby_noon_10411_1",
    "lobby_night_10411_1",
    "smalltalk_10411_1",
    "smalltalk_10411_2",
    "smalltalk_10411_3",
    "smalltalk_10411_4",
    "smalltalk_10411_5",
    "neglect_10411_1",
    "gacksung_10411_1",
    "formation_10411_1",
    "battleentry_10411_1",
    "battle_select_10411_1",
    "battle_endcommand_10411_1",
    "battle_enemy_break_10411_1",
    "battle_break_10411_1",
    "battle_kill_10411_1",
    "battle_dead_10411_1",
    "choice_success_p_10411_2",
    "choice_fail_n_10411_1",
    "battle_clear_10411_1",
    "battle_clear_ex_10411_1",
    "battle_defeat_10411_1"
   ]
  ]
 ],
 "10412": [
  [
   "Voice_Ryoshu_LEGO_10412.json",
   [
    "get_10412_1",
    "lobby_morning_10412_1",
    "lobby_noon_10412_1",
    "lobby_night_10412_1",
    "smalltalk_10412_1",
    "smalltalk_10412_2",
    "smalltalk_10412_3",
    "smalltalk_10412_4",
    "smalltalk_10412_5",
    "neglect_10412_1",
    "gacksung_10412_1",
    "formation_10412_1",
    "battleentry_10412_1",
    "battle_select_10412_1",
    "battle_endcommand_10412_1",
    "battle_enemy_break_10412_1",
    "battle_break_10412_1",
    "battle_kill_10412_1",
    "battle_dead_10412_1",
    "choice_success_p_10412_2",
    "choice_fail_n_10412_1",
    "battle_clear_10412_1",
    "battle_clear_ex_10412_1",
    "battle_defeat_10412_1"
   ]
  ]
 ],
 "10413": [
  [
   "Voice_Ryoshu_Hongyuan_10413.json",
   [
    "get_10413_1",
    "lobby_morning_10413_1",
    "lobby_noon_10413_1",
    "lobby_night_10413_1",
    "smalltalk_10413_1",
    "smalltalk_10413_2",
    "smalltalk_10413_3",
    "smalltalk_10413_4",
    "smalltalk_10413_5",
    "neglect_10413_1",
    "gacksung_10413_1",
    "formation_10413_1",
    "battleentry_10413_1",
    "battle_select_10413_1",
    "battle_endcommand_10413_1",
    "battle_enemy_break_10413_1",
    "battle_break_10413_1",
    "battle_kill_10413_1",
    "battle_dead_10413_1",
    "choice_success_p_10413_2",
    "choice_fail_n_10413_1",
    "battle_clear_10413_1",
    "battle_clear_ex_10413_1",
    "battle_defeat_10413_1"
   ]
  ]
 ],
 "10414": [
  [
   "Voice_Ryoshu_LEGOEcho_10414.json",
   [
    "get_10414_1",
    "lobby_morning_10414_1",
    "lobby_noon_10414_1",
    "lobby_night_10414_1",
    "smalltalk_10414_1",
    "smalltalk_10414_2",
    "smalltalk_10414_3",
    "smalltalk_10414_4",
    "smalltalk_10414_5",
    "neglect_10414_1",
    "gacksung_10414_1",
    "formation_10414_1",
    "battleentry_10414_1",
    "battle_select_10414_1",
    "battle_endcommand_10414_1",
    "battle_enemy_break_10414_1",
    "battle_break_10414_1",
    "battle_kill_10414_1",
    "battle_dead_10414_1",
    "choice_success_p_10414_2",
    "choice_fail_n_10414_1",
    "battle_clear_10414_1",
    "battle_clear_ex_10414_1",
    "battle_defeat_10414_1"
   ]
  ]
 ],
 "10415": [
  [
   "Voice_Ryoshu_KumoPinky_10415.json",
   [
    "get_10415_1",
    "lobby_morning_10415_1",
    "lobby_noon_10415_1",
    "lobby_night_10415_1",
    "smalltalk_10415_1",
    "smalltalk_10415_2",
    "smalltalk_10415_3",
    "smalltalk_10415_4",
    "smalltalk_10415_5",
    "neglect_10415_1",
    "gacksung_10415_1",
    "formation_10415_1",
    "battleentry_10415_1",
    "battle_select_10415_1",
    "battle_endcommand_10415_1",
    "battle_enemy_break_10415_1",
    "battle_break_10415_1",
    "battle_kill_10415_1",
    "battle_dead_10415_1",
    "choice_success_p_10415_2",
    "choice_fail_n_10415_1",
    "battle_clear_10415_1",
    "battle_clear_ex_10415_1",
    "battle_defeat_10415_1"
   ]
  ]
 ],
 "10416": [
  [
   "Voice_Ryoshu_Contem_10416.json",
   [
    "get_10416_1",
    "lobby_morning_10416_1",
    "lobby_noon_10416_1",
    "lobby_night_10416_1",
    "smalltalk_10416_1",
    "smalltalk_10416_2",
    "smalltalk_10416_3",
    "smalltalk_10416_4",
    "smalltalk_10416_5",
    "neglect_10416_1",
    "gacksung_10416_1",
    "formation_10416_1",
    "battleentry_10416_1",
    "battle_select_10416_1",
    "battle_endcommand_10416_1",
    "battle_enemy_break_10416_1",
    "battle_break_10416_1",
    "battle_kill_10416_1",
    "battle_dead_10416_1",
    "choice_success_p_10416_2",
    "choice_fail_n_10416_1",
    "battle_clear_10416_1",
    "battle_clear_ex_10416_1",
    "battle_defeat_10416_1"
   ]
  ]
 ],
 "10501": [
  [
   "Voice_Meursault_LCB_10501.json",
   [
    "get_10501_1",
    "lobby_morning_10501_1",
    "lobby_noon_10501_1",
    "lobby_night_10501_1",
    "smalltalk_10501_1",
    "smalltalk_10501_2",
    "smalltalk_10501_3",
    "neglect_10501_1",
    "formation_10501_1",
    "battleentry_10501_1",
    "battle_select_10501_1",
    "battle_endcommand_10501_1",
    "battle_enemy_break_10501_1",
    "battle_break_10501_1",
    "battle_kill_10501_1",
    "battle_allydead_10501_1",
    "choice_success_p_10501_2",
    "choice_fail_n_10501_1",
    "battle_clear_10501_1",
    "battle_clear_ex_10501_1",
    "battle_defeat_10501_1"
   ]
  ]
 ],
 "10502": [
  [
   "Voice_Meursault_LiuAsso6_10502.json",
   [
    "get_10502_1",
    "lobby_morning_10502_1",
    "lobby_noon_10502_1",
    "lobby_night_10502_1",
    "smalltalk_10502_1",
    "smalltalk_10502_2",
    "smalltalk_10502_3",
    "smalltalk_10502_4",
    "smalltalk_10502_5",
    "neglect_10502_1",
    "gacksung_10502_1",
    "formation_10502_1",
    "battleentry_10502_1",
    "battle_select_10502_1",
    "battle_endcommand_10502_1",
    "battle_enemy_break_10502_1",
    "battle_break_10502_1",
    "battle_kill_10502_1",
    "battle_allydead_10502_1",
    "choice_success_p_10502_2",
    "choice_fail_n_10502_1",
    "battle_clear_10502_1",
    "battle_clear_ex_10502_1",
    "battle_defeat_10502_1"
   ]
  ]
 ],
 "10503": [
  [
   "Voice_Meursault_Wcorp_10503.json",
   [
    "get_10503_1",
    "lobby_morning_10503_1",
    "lobby_noon_10503_1",
    "lobby_night_10503_1",
    "smalltalk_10503_1",
    "smalltalk_10503_2",
    "smalltalk_10503_3",
    "smalltalk_10503_4",
    "smalltalk_10503_5",
    "neglect_10503_1",
    "gacksung_10503_1",
    "formation_10503_1",
    "battleentry_10503_1",
    "battle_select_10503_1",
    "battle_endcommand_10503_1",
    "battle_enemy_break_10503_1",
    "battle_break_10503_1",
    "battle_kill_10503_1",
    "battle_allydead_10503_1",
    "choice_success_p_10503_2",
    "choice_fail_n_10503_1",
    "battle_clear_10503_1",
    "battle_clear_ex_10503_1",
    "battle_defeat_10503_1"
   ]
  ]
 ],
 "10504": [
  [
   "Voice_Meursault_Ncorp_10504.json",
   [
    "get_10504_1",
    "lobby_morning_10504_1",
    "lobby_noon_10504_1",
    "lobby_night_10504_1",
    "smalltalk_10504_1",
    "smalltalk_10504_2",
    "smalltalk_10504_3",
    "smalltalk_10504_4",
    "smalltalk_10504_5",
    "neglect_10504_1",
    "gacksung_10504_1",
    "formation_10504_1",
    "battleentry_10504_1",
    "battle_select_10504_1",
    "battle_endcommand_10504_1",
    "battle_enemy_break_10504_1",
    "battle_break_10504_1",
    "battle_kill_10504_1",
    "battle_dead_10504_1",
    "choice_success_p_10504_2",
    "choice_fail_n_10504_1",
    "battle_clear_10504_1",
    "battle_clear_ex_10504_1",
    "battle_defeat_10504_1"
   ]
  ]
 ],
 "10505": [
  [
   "Voice_Meursault_Kcorp_10505.json",
   [
    "get_10505_1",
    "lobby_morning_10505_1",
    "lobby_noon_10505_1",
    "lobby_night_10505_1",
    "smalltalk_10505_1",
    "smalltalk_10505_2",
    "smalltalk_10505_3",
    "smalltalk_10505_4",
    "smalltalk_10505_5",
    "neglect_10505_1",
    "gacksung_10505_1",
    "formation_10505_1",
    "battleentry_10505_1",
    "battle_select_10505_1",
    "battle_endcommand_10505_1",
    "battle_enemy_break_10505_1",
    "battle_break_10505_1",
    "battle_kill_10505_1",
    "battle_dead_10505_1",
    "choice_success_p_10505_2",
    "choice_fail_n_10505_1",
    "battle_clear_10505_1",
    "battle_clear_ex_10505_1",
    "battle_defeat_10505_1"
   ]
  ]
 ],
 "10506": [
  [
   "Voice_Meursault_Rcorp_10506.json",
   [
    "get_10506_1",
    "lobby_morning_10506_1",
    "lobby_noon_10506_1",
    "lobby_night_10506_1",
    "smalltalk_10506_1",
    "smalltalk_10506_2",
    "smalltalk_10506_3",
    "smalltalk_10506_4",
    "smalltalk_10506_5",
    "neglect_10506_1",
    "gacksung_10506_1",
    "formation_10506_1",
    "battleentry_10506_1",
    "battle_select_10506_1",
    "battle_endcommand_10506_1",
    "battle_enemy_break_10506_1",
    "battle_break_10506_1",
    "battle_kill_10506_1",
    "battle_dead_10506_1",
    "choice_success_p_10506_2",
    "choice_fail_n_10506_1",
    "battle_clear_10506_1",
    "battle_clear_ex_10506_1",
    "battle_defeat_10506_1"
   ]
  ]
 ],
 "10507": [
  [
   "Voice_Meursault_MiddleFinger_10507.json",
   [
    "get_10507_1",
    "lobby_morning_10507_1",
    "lobby_noon_10507_1",
    "lobby_night_10507_1",
    "smalltalk_10507_1",
    "smalltalk_10507_2",
    "smalltalk_10507_3",
    "smalltalk_10507_4",
    "smalltalk_10507_5",
    "neglect_10507_1",
    "gacksung_10507_1",
    "formation_10507_1",
    "battleentry_10507_1",
    "battle_select_10507_1",
    "battle_endcommand_10507_1",
    "battle_enemy_break_10507_1",
    "battle_break_10507_1",
    "battle_kill_10507_1",
    "battle_dead_10507_1",
    "choice_success_p_10507_2",
    "choice_fail_n_10507_1",
    "battle_clear_10507_1",
    "battle_clear_ex_10507_1",
    "battle_defeat_10507_1"
   ]
  ]
 ],
 "10508": [
  [
   "Voice_Meursault_SwordGroup_10508.json",
   [
    "get_10508_1",
    "lobby_morning_10508_1",
    "lobby_noon_10508_1",
    "lobby_night_10508_1",
    "smalltalk_10508_1",
    "smalltalk_10508_2",
    "smalltalk_10508_3",
    "smalltalk_10508_4",
    "smalltalk_10508_5",
    "neglect_10508_1",
    "gacksung_10508_1",
    "formation_10508_1",
    "battleentry_10508_1",
    "battle_select_10508_1",
    "battle_endcommand_10508_1",
    "battle_enemy_break_10508_1",
    "battle_break_10508_1",
    "battle_kill_10508_1",
    "battle_dead_10508_1",
    "choice_success_p_10508_2",
    "choice_fail_n_10508_1",
    "battle_clear_10508_1",
    "battle_clear_ex_10508_1",
    "battle_defeat_10508_1"
   ]
  ]
 ],
 "10509": [
  [
   "Voice_Meursault_DeadRabbit_10509.json",
   [
    "get_10509_1",
    "lobby_morning_10509_1",
    "lobby_noon_10509_1",
    "lobby_night_10509_1",
    "smalltalk_10509_1",
    "smalltalk_10509_2",
    "smalltalk_10509_3",
    "smalltalk_10509_4",
    "smalltalk_10509_5",
    "neglect_10509_1",
    "gacksung_10509_1",
    "formation_10509_1",
    "battleentry_10509_1",
    "battle_select_10509_1",
    "battle_endcommand_10509_1",
    "battle_enemy_break_10509_1",
    "battle_break_10509_1",
    "battle_kill_10509_1",
    "battle_dead_10509_1",
    "choice_success_p_10509_2",
    "choice_fail_n_10509_1",
    "battle_clear_10509_1",
    "battle_clear_ex_10509_1",
    "battle_defeat_10509_1"
   ]
  ]
 ],
 "10510": [
  [
   "Voice_Meursault_Dieci_10510.json",
   [
    "get_10510_1",
    "lobby_morning_10510_1",
    "lobby_noon_10510_1",
    "lobby_night_10510_1",
    "smalltalk_10510_1",
    "smalltalk_10510_2",
    "smalltalk_10510_3",
    "smalltalk_10510_4",
    "smalltalk_10510_5",
    "neglect_10510_1",
    "gacksung_10510_1",
    "formation_10510_1",
    "battleentry_10510_1",
    "battle_select_10510_1",
    "battle_endcommand_10510_1",
    "battle_enemy_break_10510_1",
    "battle_break_10510_1",
    "battle_kill_10510_1",
    "battle_dead_10510_1",
    "choice_success_p_10510_2",
    "choice_fail_n_10510_1",
    "battle_clear_10510_1",
    "battle_clear_ex_10510_1",
    "battle_defeat_10510_1"
   ]
  ]
 ],
 "10511": [
  [
   "Voice_Meursault_Cinq_10511.json",
   [
    "get_10511_1",
    "lobby_morning_10511_1",
    "lobby_noon_10511_1",
    "lobby_night_10511_1",
    "smalltalk_10511_1",
    "smalltalk_10511_2",
    "smalltalk_10511_3",
    "smalltalk_10511_4",
    "smalltalk_10511_5",
    "neglect_10511_1",
    "gacksung_10511_1",
    "formation_10511_1",
    "battleentry_10511_1",
    "battle_select_10511_1",
    "battle_endcommand_10511_1",
    "battle_enemy_break_10511_1",
    "battle_break_10511_1",
    "battle_kill_10511_1",
    "battle_dead_10511_1",
    "choice_success_p_10511_2",
    "choice_fail_n_10511_1",
    "battle_clear_10511_1",
    "battle_clear_ex_10511_1",
    "battle_defeat_10511_1"
   ]
  ]
 ],
 "10512": [
  [
   "Voice_Meursault_Thumb_10512.json",
   [
    "get_10512_1",
    "lobby_morning_10512_1",
    "lobby_noon_10512_1",
    "lobby_night_10512_1",
    "smalltalk_10512_1",
    "smalltalk_10512_2",
    "smalltalk_10512_3",
    "smalltalk_10512_4",
    "smalltalk_10512_5",
    "neglect_10512_1",
    "gacksung_10512_1",
    "formation_10512_1",
    "battleentry_10512_1",
    "battle_select_10512_1",
    "battle_endcommand_10512_1",
    "battle_enemy_break_10512_1",
    "battle_break_10512_1",
    "battle_kill_10512_1",
    "battle_dead_10512_1",
    "choice_success_p_10512_2",
    "choice_fail_n_10512_1",
    "battle_clear_10512_1",
    "battle_clear_ex_10512_1",
    "battle_defeat_10512_1"
   ]
  ]
 ],
 "10513": [
  [
   "Voice_Meursault_Bloodfiend_10513.json",
   [
    "get_10513_1",
    "lobby_morning_10513_1",
    "lobby_noon_10513_1",
    "lobby_night_10513_1",
    "smalltalk_10513_1",
    "smalltalk_10513_2",
    "smalltalk_10513_3",
    "smalltalk_10513_4",
    "smalltalk_10513_5",
    "neglect_10513_1",
    "gacksung_10513_1",
    "formation_10513_1",
    "battleentry_10513_1",
    "battle_select_10513_1",
    "battle_endcommand_10513_1",
    "battle_enemy_break_10513_1",
    "battle_break_10513_1",
    "battle_kill_10513_1",
    "battle_dead_10513_1",
    "choice_success_p_10513_2",
    "choice_fail_n_10513_1",
    "battle_clear_10513_1",
    "battle_clear_ex_10513_1",
    "battle_defeat_10513_1"
   ]
  ]
 ],
 "10514": [
  [
   "Voice_Meursalut_LEGO_10514.json",
   [
    "get_10514_1",
    "lobby_morning_10514_1",
    "lobby_noon_10514_1",
    "lobby_night_10514_1",
    "smalltalk_10514_1",
    "smalltalk_10514_2",
    "smalltalk_10514_3",
    "smalltalk_10514_4",
    "smalltalk_10514_5",
    "neglect_10514_1",
    "gacksung_10514_1",
    "formation_10514_1",
    "battleentry_10514_1",
    "battle_select_10514_1",
    "battle_endcommand_10514_1",
    "battle_enemy_break_10514_1",
    "battle_break_10514_1",
    "battle_kill_10514_1",
    "battle_dead_10514_1",
    "choice_success_p_10514_2",
    "choice_fail_n_10514_1",
    "battle_clear_10514_1",
    "battle_clear_ex_10514_1",
    "battle_defeat_10514_1"
   ]
  ]
 ],
 "10515": [
  [
   "Voice_Meursault_Rings_10515.json",
   [
    "get_10515_1",
    "lobby_morning_10515_1",
    "lobby_noon_10515_1",
    "lobby_night_10515_1",
    "smalltalk_10515_1",
    "smalltalk_10515_2",
    "smalltalk_10515_3",
    "smalltalk_10515_4",
    "smalltalk_10515_5",
    "neglect_10515_1",
    "gacksung_10515_1",
    "formation_10515_1",
    "battleentry_10515_1",
    "battle_select_10515_1",
    "battle_endcommand_10515_1",
    "battle_enemy_break_10515_1",
    "battle_break_10515_1",
    "battle_kill_10515_1",
    "battle_dead_10515_1",
    "choice_success_p_10515_2",
    "choice_fail_n_10515_1",
    "battle_clear_10515_1",
    "battle_clear_ex_10515_1",
    "battle_defeat_10515_1"
   ]
  ]
 ],
 "10601": [
  [
   "Voice_Honglu_LCB_10601.json",
   [
    "get_10601_1",
    "lobby_morning_10601_1",
    "lobby_noon_10601_1",
    "lobby_night_10601_1",
    "smalltalk_10601_1",
    "smalltalk_10601_2",
    "smalltalk_10601_3",
    "neglect_10601_1",
    "formation_10601_1",
    "battleentry_10601_1",
    "battle_select_10601_1",
    "battle_endcommand_10601_1",
    "battle_enemy_break_10601_1",
    "battle_break_10601_1",
    "battle_kill_10601_1",
    "battle_allydead_10601_1",
    "choice_success_p_10601_1",
    "choice_fail_n_10601_1",
    "battle_clear_10601_1",
    "battle_clear_ex_10601_1",
    "battle_defeat_10601_1"
   ]
  ]
 ],
 "10602": [
  [
   "Voice_Honglu_Kurokumo_10602.json",
   [
    "get_10602_1",
    "lobby_morning_10602_1",
    "lobby_noon_10602_1",
    "lobby_night_10602_1",
    "smalltalk_10602_1",
    "smalltalk_10602_2",
    "smalltalk_10602_3",
    "smalltalk_10602_4",
    "smalltalk_10602_5",
    "neglect_10602_1",
    "gacksung_10602_1",
    "formation_10602_1",
    "battleentry_10602_1",
    "battle_select_10602_1",
    "battle_endcommand_10602_1",
    "battle_enemy_break_10602_1",
    "battle_break_10602_1",
    "battle_kill_10602_1",
    "battle_allydead_10602_1",
    "choice_success_p_10602_1",
    "choice_fail_n_10602_1",
    "battle_clear_10602_1",
    "battle_clear_ex_10602_1",
    "battle_defeat_10602_1"
   ]
  ]
 ],
 "10603": [
  [
   "Voice_Honglu_Kongkong_10603.json",
   [
    "get_10603_1",
    "lobby_morning_10603_1",
    "lobby_noon_10603_1",
    "lobby_night_10603_1",
    "smalltalk_10603_1",
    "smalltalk_10603_2",
    "smalltalk_10603_3",
    "smalltalk_10603_4",
    "smalltalk_10603_5",
    "neglect_10603_1",
    "gacksung_10603_1",
    "formation_10603_1",
    "battleentry_10603_1",
    "battle_select_10603_1",
    "battle_endcommand_10603_1",
    "battle_enemy_break_10603_1",
    "battle_break_10603_1",
    "battle_kill_10603_1",
    "battle_allydead_10603_1",
    "choice_success_p_10603_1",
    "choice_fail_n_10603_1",
    "battle_clear_10603_1",
    "battle_clear_ex_10603_1",
    "battle_defeat_10603_1"
   ]
  ]
 ],
 "10604": [
  [
   "Voice_Honglu_LiuAsso5_10604.json",
   [
    "get_10604_1",
    "lobby_morning_10604_1",
    "lobby_noon_10604_1",
    "lobby_night_10604_1",
    "smalltalk_10604_1",
    "smalltalk_10604_2",
    "smalltalk_10604_3",
    "smalltalk_10604_4",
    "smalltalk_10604_5",
    "neglect_10604_1",
    "gacksung_10604_1",
    "formation_10604_1",
    "battleentry_10604_1",
    "battle_select_10604_1",
    "battle_endcommand_10604_1",
    "battle_enemy_break_10604_1",
    "battle_break_10604_1",
    "battle_kill_10604_1",
    "battle_dead_10604_1",
    "choice_success_p_10604_2",
    "choice_fail_n_10604_1",
    "battle_clear_10604_1",
    "battle_clear_ex_10604_1",
    "battle_defeat_10604_1"
   ]
  ]
 ],
 "10605": [
  [
   "Voice_Honglu_Kcorp_10605.json",
   [
    "get_10605_1",
    "lobby_morning_10605_1",
    "lobby_noon_10605_1",
    "lobby_night_10605_1",
    "smalltalk_10605_1",
    "smalltalk_10605_2",
    "smalltalk_10605_3",
    "smalltalk_10605_4",
    "smalltalk_10605_5",
    "neglect_10605_1",
    "gacksung_10605_1",
    "formation_10605_1",
    "battleentry_10605_1",
    "battle_select_10605_1",
    "battle_endcommand_10605_1",
    "battle_enemy_break_10605_1",
    "battle_break_10605_1",
    "battle_kill_10605_1",
    "battle_dead_10605_1",
    "choice_success_p_10605_2",
    "choice_fail_n_10605_1",
    "battle_clear_10605_1",
    "battle_clear_ex_10605_1",
    "battle_defeat_10605_1"
   ]
  ]
 ],
 "10606": [
  [
   "Voice_Honglu_Wcorp_10606.json",
   [
    "get_10606_1",
    "lobby_morning_10606_1",
    "lobby_noon_10606_1",
    "lobby_night_10606_1",
    "smalltalk_10606_1",
    "smalltalk_10606_2",
    "smalltalk_10606_3",
    "smalltalk_10606_4",
    "smalltalk_10606_5",
    "neglect_10606_1",
    "gacksung_10606_1",
    "formation_10606_1",
    "battleentry_10606_1",
    "battle_select_10606_1",
    "battle_endcommand_10606_1",
    "battle_enemy_break_10606_1",
    "battle_break_10606_1",
    "battle_kill_10606_1",
    "battle_dead_10606_1",
    "choice_success_p_10606_2",
    "choice_fail_n_10606_1",
    "battle_clear_10606_1",
    "battle_clear_ex_10606_1",
    "battle_defeat_10606_1"
   ]
  ]
 ],
 "10607": [
  [
   "Voice_Honglu_Hook_10607.json",
   [
    "get_10607_1",
    "lobby_morning_10607_1",
    "lobby_noon_10607_1",
    "lobby_night_10607_1",
    "smalltalk_10607_1",
    "smalltalk_10607_2",
    "smalltalk_10607_3",
    "smalltalk_10607_4",
    "smalltalk_10607_5",
    "neglect_10607_1",
    "gacksung_10607_1",
    "formation_10607_1",
    "battleentry_10607_1",
    "battle_select_10607_1",
    "battle_endcommand_10607_1",
    "battle_enemy_break_10607_1",
    "battle_break_10607_1",
    "battle_kill_10607_1",
    "battle_dead_10607_1",
    "choice_success_p_10607_2",
    "choice_fail_n_10607_1",
    "battle_clear_10607_1",
    "battle_clear_ex_10607_1",
    "battle_defeat_10607_1"
   ]
  ]
 ],
 "10608": [
  [
   "Voice_Honglu_Dieci_10608.json",
   [
    "get_10608_1",
    "lobby_morning_10608_1",
    "lobby_noon_10608_1",
    "lobby_night_10608_1",
    "smalltalk_10608_1",
    "smalltalk_10608_2",
    "smalltalk_10608_3",
    "smalltalk_10608_4",
    "smalltalk_10608_5",
    "neglect_10608_1",
    "gacksung_10608_1",
    "formation_10608_1",
    "battleentry_10608_1",
    "battle_select_10608_1",
    "battle_endcommand_10608_1",
    "battle_enemy_break_10608_1",
    "battle_break_10608_1",
    "battle_kill_10608_1",
    "battle_dead_10608_1",
    "choice_success_p_10608_2",
    "choice_fail_n_10608_1",
    "battle_clear_10608_1",
    "battle_clear_ex_10608_1",
    "battle_defeat_10608_1"
   ]
  ]
 ],
 "10609": [
  [
   "Voice_Honglu_Yurodivy_10609.json",
   [
    "get_10609_1",
    "lobby_morning_10609_1",
    "lobby_noon_10609_1",
    "lobby_night_10609_1",
    "smalltalk_10609_1",
    "smalltalk_10609_2",
    "smalltalk_10609_3",
    "smalltalk_10609_4",
    "smalltalk_10609_5",
    "neglect_10609_1",
    "gacksung_10609_1",
    "formation_10609_1",
    "battleentry_10609_1",
    "battle_select_10609_1",
    "battle_endcommand_10609_1",
    "battle_enemy_break_10609_1",
    "battle_break_10609_1",
    "battle_kill_10609_1",
    "battle_dead_10609_1",
    "choice_success_p_10609_2",
    "choice_fail_n_10609_1",
    "battle_clear_10609_1",
    "battle_clear_ex_10609_1",
    "battle_defeat_10609_1"
   ]
  ]
 ],
 "10610": [
  [
   "Voice_Honglu_Bloodhunter_10610.json",
   [
    "get_10610_1",
    "lobby_morning_10610_1",
    "lobby_noon_10610_1",
    "lobby_night_10610_1",
    "smalltalk_10610_1",
    "smalltalk_10610_2",
    "smalltalk_10610_3",
    "smalltalk_10610_4",
    "smalltalk_10610_5",
    "neglect_10610_1",
    "gacksung_10610_1",
    "formation_10610_1",
    "battleentry_10610_1",
    "battle_select_10610_1",
    "battle_endcommand_10610_1",
    "battle_enemy_break_10610_1",
    "battle_break_10610_1",
    "battle_kill_10610_1",
    "battle_dead_10610_1",
    "choice_success_p_10610_2",
    "choice_fail_n_10610_1",
    "battle_clear_10610_1",
    "battle_clear_ex_10610_1",
    "battle_defeat_10610_1"
   ]
  ]
 ],
 "10611": [
  [
   "Voice_Honglu_FullStop_10611.json",
   [
    "get_10611_1",
    "lobby_morning_10611_1",
    "lobby_noon_10611_1",
    "lobby_night_10611_1",
    "smalltalk_10611_1",
    "smalltalk_10611_2",
    "smalltalk_10611_3",
    "smalltalk_10611_4",
    "smalltalk_10611_5",
    "neglect_10611_1",
    "gacksung_10611_1",
    "formation_10611_1",
    "battleentry_10611_1",
    "battle_select_10611_1",
    "battle_endcommand_10611_1",
    "battle_enemy_break_10611_1",
    "battle_break_10611_1",
    "battle_kill_10611_1",
    "battle_dead_10611_1",
    "choice_success_p_10611_2",
    "choice_fail_n_10611_1",
    "battle_clear_10611_1",
    "battle_clear_ex_10611_1",
    "battle_defeat_10611_1"
   ]
  ]
 ],
 "10612": [
  [
   "Voice_Honglu_RCorp_10612.json",
   [
    "get_10612_1",
    "lobby_morning_10612_1",
    "lobby_noon_10612_1",
    "lobby_night_10612_1",
    "smalltalk_10612_1",
    "smalltalk_10612_2",
    "smalltalk_10612_3",
    "smalltalk_10612_4",
    "smalltalk_10612_5",
    "neglect_10612_1",
    "gacksung_10612_1",
    "formation_10612_1",
    "battleentry_10612_1",
    "battle_select_10612_1",
    "battle_endcommand_10612_1",
    "battle_enemy_break_10612_1",
    "battle_break_10612_1",
    "battle_kill_10612_1",
    "battle_dead_10612_1",
    "choice_success_p_10612_2",
    "choice_fail_n_10612_1",
    "battle_clear_10612_1",
    "battle_clear_ex_10612_1",
    "battle_defeat_10612_1"
   ]
  ]
 ],
 "10613": [
  [
   "Voice_Honglu_Monarch_10613.json",
   [
    "get_10613_1",
    "lobby_morning_10613_1",
    "lobby_noon_10613_1",
    "lobby_night_10613_1",
    "smalltalk_10613_1",
    "smalltalk_10613_2",
    "smalltalk_10613_3",
    "smalltalk_10613_4",
    "smalltalk_10613_5",
    "neglect_10613_1",
    "gacksung_10613_1",
    "formation_10613_1",
    "battleentry_10613_1",
    "battle_select_10613_1",
    "battle_endcommand_10613_1",
    "battle_enemy_break_10613_1",
    "battle_break_10613_1",
    "battle_kill_10613_1",
    "battle_dead_10613_1",
    "choice_success_p_10613_2",
    "choice_fail_n_10613_1",
    "battle_clear_10613_1",
    "battle_clear_ex_10613_1",
    "battle_defeat_10613_1"
   ]
  ]
 ],
 "10614": [
  [
   "Voice_Honglu_KumoRings_10614.json",
   [
    "get_10614_1",
    "lobby_morning_10614_1",
    "lobby_noon_10614_1",
    "lobby_night_10614_1",
    "smalltalk_10614_1",
    "smalltalk_10614_2",
    "smalltalk_10614_3",
    "smalltalk_10614_4",
    "smalltalk_10614_5",
    "neglect_10614_1",
    "gacksung_10614_1",
    "formation_10614_1",
    "battleentry_10614_1",
    "battle_select_10614_1",
    "battle_endcommand_10614_1",
    "battle_enemy_break_10614_1",
    "battle_break_10614_1",
    "battle_kill_10614_1",
    "battle_dead_10614_1",
    "choice_success_p_10614_2",
    "choice_fail_n_10614_1",
    "battle_clear_10614_1",
    "battle_clear_ex_10614_1",
    "battle_defeat_10614_1"
   ]
  ]
 ],
 "10615": [
  [
   "Voice_Honglu_SCorp_10615.json",
   [
    "get_10615_1",
    "lobby_morning_10615_1",
    "lobby_noon_10615_1",
    "lobby_night_10615_1",
    "smalltalk_10615_1",
    "smalltalk_10615_2",
    "smalltalk_10615_3",
    "smalltalk_10615_4",
    "smalltalk_10615_5",
    "neglect_10615_1",
    "gacksung_10615_1",
    "formation_10615_1",
    "battleentry_10615_1",
    "battle_select_10615_1",
    "battle_endcommand_10615_1",
    "battle_enemy_break_10615_1",
    "battle_break_10615_1",
    "battle_kill_10615_1",
    "battle_dead_10615_1",
    "choice_success_p_10615_2",
    "choice_fail_n_10615_1",
    "battle_clear_10615_1",
    "battle_clear_ex_10615_1",
    "battle_defeat_10615_1"
   ]
  ]
 ],
 "10616": [
  [
   "Voice_Honglu_EastCinq_10616.json",
   [
    "get_10616_1",
    "lobby_morning_10616_1",
    "lobby_noon_10616_1",
    "lobby_night_10616_1",
    "smalltalk_10616_1",
    "smalltalk_10616_2",
    "smalltalk_10616_3",
    "smalltalk_10616_4",
    "smalltalk_10616_5",
    "neglect_10616_1",
    "gacksung_10616_1",
    "formation_10616_1",
    "battleentry_10616_1",
    "battle_select_10616_1",
    "battle_endcommand_10616_1",
    "battle_enemy_break_10616_1",
    "battle_break_10616_1",
    "battle_kill_10616_1",
    "battle_dead_10616_1",
    "choice_success_p_10616_2",
    "choice_fail_n_10616_1",
    "battle_clear_10616_1",
    "battle_clear_ex_10616_1",
    "battle_defeat_10616_1"
   ]
  ]
 ],
 "10617": [
  [
   "Voice_Honglu_Contem_10617.json",
   [
    "get_10617_1",
    "lobby_morning_10617_1",
    "lobby_noon_10617_1",
    "lobby_night_10617_1",
    "smalltalk_10617_1",
    "smalltalk_10617_2",
    "smalltalk_10617_3",
    "smalltalk_10617_4",
    "smalltalk_10617_5",
    "neglect_10617_1",
    "gacksung_10617_1",
    "formation_10617_1",
    "battleentry_10617_1",
    "battle_select_10617_1",
    "battle_endcommand_10617_1",
    "battle_enemy_break_10617_1",
    "battle_break_10617_1",
    "battle_kill_10617_1",
    "battle_dead_10617_1",
    "choice_success_p_10617_2",
    "choice_fail_n_10617_1",
    "battle_clear_10617_1",
    "battle_clear_ex_10617_1",
    "battle_defeat_10617_1"
   ]
  ]
 ],
 "10701": [
  [
   "Voice_Heathcliff_LCB_10701.json",
   [
    "get_10701_1",
    "lobby_morning_10701_1",
    "lobby_noon_10701_1",
    "lobby_night_10701_1",
    "smalltalk_10701_1",
    "smalltalk_10701_2",
    "smalltalk_10701_3",
    "neglect_10701_1",
    "formation_10701_1",
    "battleentry_10701_1",
    "battle_select_10701_1",
    "battle_endcommand_10701_1",
    "battle_enemy_break_10701_1",
    "battle_break_10701_1",
    "battle_kill_10701_1",
    "battle_allydead_10701_1",
    "choice_success_p_10701_1",
    "choice_fail_n_10701_1",
    "battle_clear_10701_1",
    "battle_clear_ex_10701_1",
    "battle_defeat_10701_1"
   ]
  ]
 ],
 "10702": [
  [
   "Voice_Heathcliff_ShiAsso4_10702.json",
   [
    "get_10702_1",
    "lobby_morning_10702_1",
    "lobby_noon_10702_1",
    "lobby_night_10702_1",
    "smalltalk_10702_1",
    "smalltalk_10702_2",
    "smalltalk_10702_3",
    "smalltalk_10702_4",
    "smalltalk_10702_5",
    "neglect_10702_1",
    "gacksung_10702_1",
    "formation_10702_1",
    "battleentry_10702_1",
    "battle_select_10702_1",
    "battle_endcommand_10702_1",
    "battle_enemy_break_10702_1",
    "battle_break_10702_1",
    "battle_kill_10702_1",
    "battle_allydead_10702_1",
    "choice_success_p_10702_1",
    "choice_fail_n_10702_1",
    "battle_clear_10702_1",
    "battle_clear_ex_10702_1",
    "battle_defeat_10702_1"
   ]
  ]
 ],
 "10703": [
  [
   "Voice_Heathcliff_RCorp4_10703.json",
   [
    "get_10703_1",
    "lobby_morning_10703_1",
    "lobby_noon_10703_1",
    "lobby_night_10703_1",
    "smalltalk_10703_1",
    "smalltalk_10703_2",
    "smalltalk_10703_3",
    "smalltalk_10703_4",
    "smalltalk_10703_5",
    "neglect_10703_1",
    "gacksung_10703_1",
    "formation_10703_1",
    "battleentry_10703_1",
    "battle_select_10703_1",
    "battle_endcommand_10703_1",
    "battle_enemy_break_10703_1",
    "battle_break_10703_1",
    "battle_kill_10703_1",
    "battle_allydead_10703_1",
    "choice_success_p_10703_1",
    "choice_fail_n_10703_1",
    "battle_clear_10703_1",
    "battle_clear_ex_10703_1",
    "battle_defeat_10703_1"
   ]
  ]
 ],
 "10704": [
  [
   "Voice_Heathcliff_Ncorp_10704.json",
   [
    "get_10704_1",
    "lobby_morning_10704_1",
    "lobby_noon_10704_1",
    "lobby_night_10704_1",
    "smalltalk_10704_1",
    "smalltalk_10704_2",
    "smalltalk_10704_3",
    "smalltalk_10704_4",
    "smalltalk_10704_5",
    "neglect_10704_1",
    "gacksung_10704_1",
    "formation_10704_1",
    "battleentry_10704_1",
    "battle_select_10704_1",
    "battle_endcommand_10704_1",
    "battle_enemy_break_10704_1",
    "battle_break_10704_1",
    "battle_kill_10704_1",
    "battle_dead_10704_1",
    "choice_success_p_10704_2",
    "choice_fail_n_10704_1",
    "battle_clear_10704_1",
    "battle_clear_ex_10704_1",
    "battle_defeat_10704_1"
   ]
  ]
 ],
 "10705": [
  [
   "Voice_Heathcliff_LEGO_10705.json",
   [
    "get_10705_1",
    "lobby_morning_10705_1",
    "lobby_noon_10705_1",
    "lobby_night_10705_1",
    "smalltalk_10705_1",
    "smalltalk_10705_2",
    "smalltalk_10705_3",
    "smalltalk_10705_4",
    "smalltalk_10705_5",
    "neglect_10705_1",
    "gacksung_10705_1",
    "formation_10705_1",
    "battleentry_10705_1",
    "battle_select_10705_1",
    "battle_endcommand_10705_1",
    "battle_enemy_break_10705_1",
    "battle_break_10705_1",
    "battle_kill_10705_1",
    "battle_dead_10705_1",
    "choice_success_p_10705_2",
    "choice_fail_n_10705_1",
    "battle_clear_10705_1",
    "battle_clear_ex_10705_1",
    "battle_defeat_10705_1"
   ]
  ]
 ],
 "10706": [
  [
   "Voice_Heathcliff_Seven_10706.json",
   [
    "get_10706_1",
    "lobby_morning_10706_1",
    "lobby_noon_10706_1",
    "lobby_night_10706_1",
    "smalltalk_10706_1",
    "smalltalk_10706_2",
    "smalltalk_10706_3",
    "smalltalk_10706_4",
    "smalltalk_10706_5",
    "neglect_10706_1",
    "gacksung_10706_1",
    "formation_10706_1",
    "battleentry_10706_1",
    "battle_select_10706_1",
    "battle_endcommand_10706_1",
    "battle_enemy_break_10706_1",
    "battle_break_10706_1",
    "battle_kill_10706_1",
    "battle_dead_10706_1",
    "choice_success_p_10706_2",
    "choice_fail_n_10706_1",
    "battle_clear_10706_1",
    "battle_clear_ex_10706_1",
    "battle_defeat_10706_1"
   ]
  ]
 ],
 "10707": [
  [
   "Voice_Heathcliff_Qui_10707.json",
   [
    "get_10707_1",
    "lobby_morning_10707_1",
    "lobby_noon_10707_1",
    "lobby_night_10707_1",
    "smalltalk_10707_1",
    "smalltalk_10707_2",
    "smalltalk_10707_3",
    "smalltalk_10707_4",
    "smalltalk_10707_5",
    "neglect_10707_1",
    "gacksung_10707_1",
    "formation_10707_1",
    "battleentry_10707_1",
    "battle_select_10707_1",
    "battle_endcommand_10707_1",
    "battle_enemy_break_10707_1",
    "battle_break_10707_1",
    "battle_kill_10707_1",
    "battle_dead_10707_1",
    "choice_success_p_10707_2",
    "choice_fail_n_10707_1",
    "battle_clear_10707_1",
    "battle_clear_ex_10707_1",
    "battle_defeat_10707_1"
   ]
  ]
 ],
 "10708": [
  [
   "Voice_Heathcliff_Oufi_10708.json",
   [
    "get_10708_1",
    "lobby_morning_10708_1",
    "lobby_noon_10708_1",
    "lobby_night_10708_1",
    "smalltalk_10708_1",
    "smalltalk_10708_2",
    "smalltalk_10708_3",
    "smalltalk_10708_4",
    "smalltalk_10708_5",
    "neglect_10708_1",
    "gacksung_10708_1",
    "formation_10708_1",
    "battleentry_10708_1",
    "battle_select_10708_1",
    "battle_endcommand_10708_1",
    "battle_enemy_break_10708_1",
    "battle_break_10708_1",
    "battle_kill_10708_1",
    "battle_dead_10708_1",
    "choice_success_p_10708_2",
    "choice_fail_n_10708_1",
    "battle_clear_10708_1",
    "battle_clear_ex_10708_1",
    "battle_defeat_10708_1"
   ]
  ]
 ],
 "10709": [
  [
   "Voice_Heathcliff_Meca_10709.json",
   [
    "get_10709_1",
    "lobby_morning_10709_1",
    "lobby_noon_10709_1",
    "lobby_night_10709_1",
    "smalltalk_10709_1",
    "smalltalk_10709_2",
    "smalltalk_10709_3",
    "smalltalk_10709_4",
    "smalltalk_10709_5",
    "neglect_10709_1",
    "gacksung_10709_1",
    "formation_10709_1",
    "battleentry_10709_1",
    "battle_select_10709_1",
    "battle_endcommand_10709_1",
    "battle_enemy_break_10709_1",
    "battle_break_10709_1",
    "battle_kill_10709_1",
    "battle_dead_10709_1",
    "choice_success_p_10709_2",
    "choice_fail_n_10709_1",
    "battle_clear_10709_1",
    "battle_clear_ex_10709_1",
    "battle_defeat_10709_1"
   ]
  ]
 ],
 "10710": [
  [
   "Voice_Heathcliff_Erlking_10710.json",
   [
    "get_10710_1",
    "lobby_morning_10710_1",
    "lobby_noon_10710_1",
    "lobby_night_10710_1",
    "smalltalk_10710_1",
    "smalltalk_10710_2",
    "smalltalk_10710_3",
    "smalltalk_10710_4",
    "smalltalk_10710_5",
    "neglect_10710_1",
    "gacksung_10710_1",
    "formation_10710_1",
    "battleentry_10710_1",
    "battle_select_10710_1",
    "battle_select_10710_2",
    "battle_select_10710_3",
    "battle_endcommand_10710_1",
    "battle_enemy_break_10710_1",
    "battle_break_10710_1",
    "battle_kill_10710_1",
    "battle_kill_10710_2",
    "battle_kill_10710_3",
    "battle_dead_10710_1",
    "choice_success_p_10710_2",
    "choice_fail_n_10710_1",
    "battle_clear_10710_1",
    "battle_clear_ex_10710_1",
    "battle_defeat_10710_1"
   ]
  ],
  [
   "Voice_Heathcliff_Erlking_10710A.json",
   [
    "lobby_noon_10710_1",
    "smalltalk_10710_3",
    "smalltalk_10710_4",
    "gacksung_10710_1",
    "battleentry_10710_1",
    "battle_select_10710_1",
    "battle_select_10710_2",
    "battle_select_10710_3",
    "battle_endcommand_10710_1",
    "battle_enemy_break_10710_1",
    "battle_break_10710_1",
    "battle_kill_10710_1",
    "battle_kill_10710_2",
    "battle_kill_10710_3",
    "battle_dead_10710_1",
    "choice_success_p_10710_2",
    "choice_fail_n_10710_1",
    "battle_defeat_10710_1",
    "get_10710_1_A",
    "lobby_morning_10710_1_A",
    "lobby_night_10710_1_A",
    "smalltalk_10710_1_A",
    "smalltalk_10710_2_A",
    "smalltalk_10710_5_A",
    "neglect_10710_1_A",
    "formation_10710_1_A",
    "battle_clear_10710_1_A",
    "battle_clear_ex_10710_1_A"
   ]
  ]
 ],
 "10711": [
  [
   "Voice_Heathcliff_Fullstop_10711.json",
   [
    "get_10711_1",
    "lobby_morning_10711_1",
    "lobby_noon_10711_1",
    "lobby_night_10711_1",
    "smalltalk_10711_1",
    "smalltalk_10711_2",
    "smalltalk_10711_3",
    "smalltalk_10711_4",
    "smalltalk_10711_5",
    "neglect_10711_1",
    "gacksung_10711_1",
    "formation_10711_1",
    "battleentry_10711_1",
    "battle_select_10711_1",
    "battle_endcommand_10711_1",
    "battle_enemy_break_10711_1",
    "battle_break_10711_1",
    "battle_kill_10711_1",
    "battle_dead_10711_1",
    "choice_success_p_10711_2",
    "choice_fail_n_10711_1",
    "battle_clear_10711_1",
    "battle_clear_ex_10711_1",
    "battle_defeat_10711_1"
   ]
  ]
 ],
 "10712": [
  [
   "Voice_Heathcliff_Kurokumo_10712.json",
   [
    "get_10712_1",
    "lobby_morning_10712_1",
    "lobby_noon_10712_1",
    "lobby_night_10712_1",
    "smalltalk_10712_1",
    "smalltalk_10712_2",
    "smalltalk_10712_3",
    "smalltalk_10712_4",
    "smalltalk_10712_5",
    "neglect_10712_1",
    "gacksung_10712_1",
    "formation_10712_1",
    "battleentry_10712_1",
    "battle_select_10712_1",
    "battle_endcommand_10712_1",
    "battle_enemy_break_10712_1",
    "battle_break_10712_1",
    "battle_kill_10712_1",
    "battle_dead_10712_1",
    "choice_success_p_10712_2",
    "choice_fail_n_10712_1",
    "battle_clear_10712_1",
    "battle_clear_ex_10712_1",
    "battle_defeat_10712_1"
   ]
  ]
 ],
 "10713": [
  [
   "Voice_Heathcliff_WCorp_10713.json",
   [
    "get_10713_1",
    "lobby_morning_10713_1",
    "lobby_noon_10713_1",
    "lobby_night_10713_1",
    "smalltalk_10713_1",
    "smalltalk_10713_2",
    "smalltalk_10713_3",
    "smalltalk_10713_4",
    "smalltalk_10713_5",
    "neglect_10713_1",
    "gacksung_10713_1",
    "formation_10713_1",
    "battleentry_10713_1",
    "battle_select_10713_1",
    "battle_endcommand_10713_1",
    "battle_enemy_break_10713_1",
    "battle_break_10713_1",
    "battle_kill_10713_1",
    "battle_dead_10713_1",
    "choice_success_p_10713_2",
    "choice_fail_n_10713_1",
    "battle_clear_10713_1",
    "battle_clear_ex_10713_1",
    "battle_defeat_10713_1"
   ]
  ]
 ],
 "10714": [
  [
   "Voice_Heathcliff_Heishou_10714.json",
   [
    "get_10714_1",
    "lobby_morning_10714_1",
    "lobby_noon_10714_1",
    "lobby_night_10714_1",
    "smalltalk_10714_1",
    "smalltalk_10714_2",
    "smalltalk_10714_3",
    "smalltalk_10714_4",
    "smalltalk_10714_5",
    "neglect_10714_1",
    "gacksung_10714_1",
    "formation_10714_1",
    "battleentry_10714_1",
    "battle_select_10714_1",
    "battle_endcommand_10714_1",
    "battle_enemy_break_10714_1",
    "battle_break_10714_1",
    "battle_kill_10714_1",
    "battle_dead_10714_1",
    "choice_success_p_10714_2",
    "choice_fail_n_10714_1",
    "battle_clear_10714_1",
    "battle_clear_ex_10714_1",
    "battle_defeat_10714_1"
   ]
  ]
 ],
 "10715": [
  [
   "Voice_Heathcliff_Middle_10715.json",
   [
    "get_10715_1",
    "lobby_morning_10715_1",
    "lobby_noon_10715_1",
    "lobby_night_10715_1",
    "smalltalk_10715_1",
    "smalltalk_10715_2",
    "smalltalk_10715_3",
    "smalltalk_10715_4",
    "smalltalk_10715_5",
    "neglect_10715_1",
    "gacksung_10715_1",
    "formation_10715_1",
    "battleentry_10715_1",
    "battle_select_10715_1",
    "battle_endcommand_10715_1",
    "battle_enemy_break_10715_1",
    "battle_break_10715_1",
    "battle_kill_10715_1",
    "battle_dead_10715_1",
    "choice_success_p_10715_2",
    "choice_fail_n_10715_1",
    "battle_clear_10715_1",
    "battle_clear_ex_10715_1",
    "battle_defeat_10715_1"
   ]
  ]
 ],
 "10716": [
  [
   "Voice_Heathcliff_KumoThumb_10716.json",
   [
    "get_10716_1",
    "lobby_morning_10716_1",
    "lobby_noon_10716_1",
    "lobby_night_10716_1",
    "smalltalk_10716_1",
    "smalltalk_10716_2",
    "smalltalk_10716_3",
    "smalltalk_10716_4",
    "smalltalk_10716_5",
    "neglect_10716_1",
    "gacksung_10716_1",
    "formation_10716_1",
    "battleentry_10716_1",
    "battle_select_10716_1",
    "battle_endcommand_10716_1",
    "battle_enemy_break_10716_1",
    "battle_break_10716_1",
    "battle_kill_10716_1",
    "battle_dead_10716_1",
    "choice_success_p_10716_2",
    "choice_fail_n_10716_1",
    "battle_clear_10716_1",
    "battle_clear_ex_10716_1",
    "battle_defeat_10716_1"
   ]
  ]
 ],
 "10717": [
  [
   "Voice_Heathcliff_Contem_10717.json",
   [
    "get_10717_1",
    "lobby_morning_10717_1",
    "lobby_noon_10717_1",
    "lobby_night_10717_1",
    "smalltalk_10717_1",
    "smalltalk_10717_2",
    "smalltalk_10717_3",
    "smalltalk_10717_4",
    "smalltalk_10717_5",
    "neglect_10717_1",
    "gacksung_10717_1",
    "formation_10717_1",
    "battleentry_10717_1",
    "battle_select_10717_1",
    "battle_endcommand_10717_1",
    "battle_enemy_break_10717_1",
    "battle_break_10717_1",
    "battle_kill_10717_1",
    "battle_dead_10717_1",
    "choice_success_p_10717_2",
    "choice_fail_n_10717_1",
    "battle_clear_10717_1",
    "battle_clear_ex_10717_1",
    "battle_defeat_10717_1"
   ]
  ]
 ],
 "10801": [
  [
   "Voice_Ishmael_LCB_10801.json",
   [
    "get_10801_1",
    "lobby_morning_10801_1",
    "lobby_noon_10801_1",
    "lobby_night_10801_1",
    "smalltalk_10801_1",
    "smalltalk_10801_2",
    "smalltalk_10801_3",
    "smalltalk_10801_4",
    "smalltalk_10801_5",
    "neglect_10801_1",
    "formation_10801_1",
    "battleentry_10801_1",
    "battle_select_10801_1",
    "battle_endcommand_10801_1",
    "battle_enemy_break_10801_1",
    "battle_break_10801_1",
    "battle_kill_10801_1",
    "battle_allydead_10801_1",
    "choice_success_p_10801_1",
    "choice_fail_n_10801_1",
    "battle_clear_10801_1",
    "battle_clear_ex_10801_1",
    "battle_defeat_10801_1"
   ]
  ]
 ],
 "10802": [
  [
   "Voice_Ishmael_RCorp4_10802.json",
   [
    "get_10802_1",
    "lobby_morning_10802_1",
    "lobby_noon_10802_1",
    "lobby_night_10802_1",
    "smalltalk_10802_1",
    "smalltalk_10802_2",
    "smalltalk_10802_3",
    "smalltalk_10802_4",
    "smalltalk_10802_5",
    "neglect_10802_1",
    "gacksung_10802_1",
    "formation_10802_1",
    "battleentry_10802_1",
    "battle_select_10802_1",
    "battle_endcommand_10802_1",
    "battle_enemy_break_10802_1",
    "battle_break_10802_1",
    "battle_kill_10802_1",
    "battle_allydead_10802_1",
    "choice_success_p_10802_1",
    "choice_fail_n_10802_1",
    "battle_clear_10802_1",
    "battle_clear_ex_10802_1",
    "battle_defeat_10802_1"
   ]
  ]
 ],
 "10803": [
  [
   "Voice_Ishmael_ShiAsso5_10803.json",
   [
    "get_10803_1",
    "lobby_morning_10803_1",
    "lobby_noon_10803_1",
    "lobby_night_10803_1",
    "smalltalk_10803_1",
    "smalltalk_10803_2",
    "smalltalk_10803_3",
    "smalltalk_10803_4",
    "smalltalk_10803_5",
    "neglect_10803_1",
    "gacksung_10803_1",
    "formation_10803_1",
    "battleentry_10803_1",
    "battle_select_10803_1",
    "battle_endcommand_10803_1",
    "battle_enemy_break_10803_1",
    "battle_break_10803_1",
    "battle_kill_10803_1",
    "battle_allydead_10803_1",
    "choice_success_p_10803_1",
    "choice_fail_n_10803_1",
    "battle_clear_10803_1",
    "battle_clear_ex_10803_1",
    "battle_defeat_10803_1"
   ]
  ]
 ],
 "10804": [
  [
   "Voice_Ishmael_Sode_10804.json",
   [
    "get_10804_1",
    "lobby_morning_10804_1",
    "lobby_noon_10804_1",
    "lobby_night_10804_1",
    "smalltalk_10804_1",
    "smalltalk_10804_2",
    "smalltalk_10804_3",
    "smalltalk_10804_4",
    "smalltalk_10804_5",
    "gacksung_10804_1",
    "neglect_10804_1",
    "formation_10804_1",
    "battleentry_10804_1",
    "battle_select_10804_1",
    "battle_endcommand_10804_1",
    "battle_enemy_break_10804_1",
    "battle_break_10804_1",
    "battle_kill_10804_1",
    "battle_allydead_10804_1",
    "choice_success_p_10804_1",
    "choice_fail_n_10804_1",
    "battle_clear_10804_1",
    "battle_clear_ex_10804_1",
    "battle_defeat_10804_1"
   ]
  ]
 ],
 "10805": [
  [
   "Voice_Ishmael_LEGO_10805.json",
   [
    "get_10805_1",
    "lobby_morning_10805_1",
    "lobby_noon_10805_1",
    "lobby_night_10805_1",
    "smalltalk_10805_1",
    "smalltalk_10805_2",
    "smalltalk_10805_3",
    "smalltalk_10805_4",
    "smalltalk_10805_5",
    "gacksung_10805_1",
    "neglect_10805_1",
    "formation_10805_1",
    "battleentry_10805_1",
    "battle_select_10805_1",
    "battle_endcommand_10805_1",
    "battle_enemy_break_10805_1",
    "battle_break_10805_1",
    "battle_kill_10805_1",
    "battle_dead_10805_1",
    "choice_success_p_10805_2",
    "choice_fail_n_10805_1",
    "battle_clear_10805_1",
    "battle_clear_ex_10805_1",
    "battle_defeat_10805_1"
   ]
  ]
 ],
 "10806": [
  [
   "Voice_Ishmael_LiuAsso4_10806.json",
   [
    "get_10806_1",
    "lobby_morning_10806_1",
    "lobby_noon_10806_1",
    "lobby_night_10806_1",
    "smalltalk_10806_1",
    "smalltalk_10806_2",
    "smalltalk_10806_3",
    "smalltalk_10806_4",
    "smalltalk_10806_5",
    "gacksung_10806_1",
    "neglect_10806_1",
    "formation_10806_1",
    "battleentry_10806_1",
    "battle_select_10806_1",
    "battle_endcommand_10806_1",
    "battle_enemy_break_10806_1",
    "battle_break_10806_1",
    "battle_kill_10806_1",
    "battle_dead_10806_1",
    "choice_success_p_10806_2",
    "choice_fail_n_10806_1",
    "battle_clear_10806_1",
    "battle_clear_ex_10806_1",
    "battle_defeat_10806_1"
   ]
  ]
 ],
 "10807": [
  [
   "Voice_Ishmael_Ucorp_10807.json",
   [
    "get_10807_1",
    "lobby_morning_10807_1",
    "lobby_noon_10807_1",
    "lobby_night_10807_1",
    "smalltalk_10807_1",
    "smalltalk_10807_2",
    "smalltalk_10807_3",
    "smalltalk_10807_4",
    "smalltalk_10807_5",
    "gacksung_10807_1",
    "neglect_10807_1",
    "formation_10807_1",
    "battleentry_10807_1",
    "battle_select_10807_1",
    "battle_endcommand_10807_1",
    "battle_enemy_break_10807_1",
    "battle_break_10807_1",
    "battle_kill_10807_1",
    "battle_dead_10807_1",
    "choice_success_p_10807_2",
    "choice_fail_n_10807_1",
    "battle_clear_10807_1",
    "battle_clear_ex_10807_1",
    "battle_defeat_10807_1"
   ]
  ]
 ],
 "10808": [
  [
   "Voice_Ishmael_Ahab_10808.json",
   [
    "get_10808_1",
    "lobby_morning_10808_1",
    "lobby_noon_10808_1",
    "lobby_night_10808_1",
    "smalltalk_10808_1",
    "smalltalk_10808_2",
    "smalltalk_10808_3",
    "smalltalk_10808_4",
    "smalltalk_10808_5",
    "gacksung_10808_1",
    "neglect_10808_1",
    "formation_10808_1",
    "battleentry_10808_1",
    "battle_select_10808_1",
    "battle_endcommand_10808_1",
    "battle_enemy_break_10808_1",
    "battle_break_10808_1",
    "battle_kill_10808_1",
    "battle_dead_10808_1",
    "choice_success_p_10808_2",
    "choice_fail_n_10808_1",
    "battle_clear_10808_1",
    "battle_clear_ex_10808_1",
    "battle_defeat_10808_1"
   ]
  ]
 ],
 "10809": [
  [
   "Voice_Ishmael_Butler_10809.json",
   [
    "get_10809_1",
    "lobby_morning_10809_1",
    "lobby_noon_10809_1",
    "lobby_night_10809_1",
    "smalltalk_10809_1",
    "smalltalk_10809_2",
    "smalltalk_10809_3",
    "smalltalk_10809_4",
    "smalltalk_10809_5",
    "gacksung_10809_1",
    "neglect_10809_1",
    "formation_10809_1",
    "battleentry_10809_1",
    "battle_select_10809_1",
    "battle_endcommand_10809_1",
    "battle_enemy_break_10809_1",
    "battle_break_10809_1",
    "battle_kill_10809_1",
    "battle_dead_10809_1",
    "choice_success_p_10809_2",
    "choice_fail_n_10809_1",
    "battle_clear_10809_1",
    "battle_clear_ex_10809_1",
    "battle_defeat_10809_1"
   ]
  ]
 ],
 "10810": [
  [
   "Voice_Ishmael_Zwei_10810.json",
   [
    "get_10810_1",
    "lobby_morning_10810_1",
    "lobby_noon_10810_1",
    "lobby_night_10810_1",
    "smalltalk_10810_1",
    "smalltalk_10810_2",
    "smalltalk_10810_3",
    "smalltalk_10810_4",
    "smalltalk_10810_5",
    "gacksung_10810_1",
    "neglect_10810_1",
    "formation_10810_1",
    "battleentry_10810_1",
    "battle_select_10810_1",
    "battle_endcommand_10810_1",
    "battle_enemy_break_10810_1",
    "battle_break_10810_1",
    "battle_kill_10810_1",
    "battle_dead_10810_1",
    "choice_success_p_10810_2",
    "choice_fail_n_10810_1",
    "battle_clear_10810_1",
    "battle_clear_ex_10810_1",
    "battle_defeat_10810_1"
   ]
  ]
 ],
 "10811": [
  [
   "Voice_Ishmael_Kurokumo_10811.json",
   [
    "get_10811_1",
    "lobby_morning_10811_1",
    "lobby_noon_10811_1",
    "lobby_night_10811_1",
    "smalltalk_10811_1",
    "smalltalk_10811_2",
    "smalltalk_10811_3",
    "smalltalk_10811_4",
    "smalltalk_10811_5",
    "gacksung_10811_1",
    "neglect_10811_1",
    "formation_10811_1",
    "battleentry_10811_1",
    "battle_select_10811_1",
    "battle_endcommand_10811_1",
    "battle_enemy_break_10811_1",
    "battle_break_10811_1",
    "battle_kill_10811_1",
    "battle_dead_10811_1",
    "choice_success_p_10811_2",
    "choice_fail_n_10811_1",
    "battle_clear_10811_1",
    "battle_clear_ex_10811_1",
    "battle_defeat_10811_1"
   ]
  ]
 ],
 "10812": [
  [
   "Voice_Ishmael_Xichun_10812.json",
   [
    "get_10812_1",
    "lobby_morning_10812_1",
    "lobby_noon_10812_1",
    "lobby_night_10812_1",
    "smalltalk_10812_1",
    "smalltalk_10812_2",
    "smalltalk_10812_3",
    "smalltalk_10812_4",
    "smalltalk_10812_5",
    "gacksung_10812_1",
    "neglect_10812_1",
    "formation_10812_1",
    "battleentry_10812_1",
    "battle_select_10812_1",
    "battle_endcommand_10812_1",
    "battle_enemy_break_10812_1",
    "battle_break_10812_1",
    "battle_kill_10812_1",
    "battle_dead_10812_1",
    "choice_success_p_10812_2",
    "choice_fail_n_10812_1",
    "battle_clear_10812_1",
    "battle_clear_ex_10812_1",
    "battle_defeat_10812_1"
   ]
  ]
 ],
 "10813": [
  [
   "Voice_Ishmael_Hanafuda_10813.json",
   [
    "get_10813_1",
    "lobby_morning_10813_1",
    "lobby_noon_10813_1",
    "lobby_night_10813_1",
    "smalltalk_10813_1",
    "smalltalk_10813_2",
    "smalltalk_10813_3",
    "smalltalk_10813_4",
    "smalltalk_10813_5",
    "gacksung_10813_1",
    "neglect_10813_1",
    "formation_10813_1",
    "battleentry_10813_1",
    "battle_select_10813_1",
    "battle_endcommand_10813_1",
    "battle_enemy_break_10813_1",
    "battle_break_10813_1",
    "battle_kill_10813_1",
    "battle_dead_10813_1",
    "choice_success_p_10813_2",
    "choice_fail_n_10813_1",
    "battle_clear_10813_1",
    "battle_clear_ex_10813_1",
    "battle_defeat_10813_1"
   ]
  ]
 ],
 "10814": [
  [
   "Voice_Ishmael_KumoMiddle_10814.json",
   [
    "get_10814_1",
    "lobby_morning_10814_1",
    "lobby_noon_10814_1",
    "lobby_night_10814_1",
    "smalltalk_10814_1",
    "smalltalk_10814_2",
    "smalltalk_10814_3",
    "smalltalk_10814_4",
    "smalltalk_10814_5",
    "gacksung_10814_1",
    "neglect_10814_1",
    "formation_10814_1",
    "battleentry_10814_1",
    "battle_select_10814_1",
    "battle_endcommand_10814_1",
    "battle_enemy_break_10814_1",
    "battle_break_10814_1",
    "battle_kill_10814_1",
    "battle_dead_10814_1",
    "choice_success_p_10814_2",
    "choice_fail_n_10814_1",
    "battle_clear_10814_1",
    "battle_clear_ex_10814_1",
    "battle_defeat_10814_1"
   ]
  ]
 ],
 "10815": [
  [
   "Voice_Ishmael_LCD_10815.json",
   [
    "get_10815_1",
    "lobby_morning_10815_1",
    "lobby_noon_10815_1",
    "lobby_night_10815_1",
    "smalltalk_10815_1",
    "smalltalk_10815_2",
    "smalltalk_10815_3",
    "smalltalk_10815_4",
    "smalltalk_10815_5",
    "gacksung_10815_1",
    "neglect_10815_1",
    "formation_10815_1",
    "battleentry_10815_1",
    "battle_select_10815_1",
    "battle_endcommand_10815_1",
    "battle_enemy_break_10815_1",
    "battle_break_10815_1",
    "battle_kill_10815_1",
    "battle_dead_10815_1",
    "choice_success_p_10815_2",
    "choice_fail_n_10815_1",
    "battle_clear_10815_1",
    "battle_clear_ex_10815_1",
    "battle_defeat_10815_1"
   ]
  ]
 ],
 "10816": [
  [
   "Voice_Ishmael_Contem_10816.json",
   [
    "get_10816_1",
    "lobby_morning_10816_1",
    "lobby_noon_10816_1",
    "lobby_night_10816_1",
    "smalltalk_10816_1",
    "smalltalk_10816_2",
    "smalltalk_10816_3",
    "smalltalk_10816_4",
    "smalltalk_10816_5",
    "gacksung_10816_1",
    "neglect_10816_1",
    "formation_10816_1",
    "battleentry_10816_1",
    "battle_select_10816_1",
    "battle_endcommand_10816_1",
    "battle_enemy_break_10816_1",
    "battle_break_10816_1",
    "battle_kill_10816_1",
    "battle_dead_10816_1",
    "choice_success_p_10816_2",
    "choice_fail_n_10816_1",
    "battle_clear_10816_1",
    "battle_clear_ex_10816_1",
    "battle_defeat_10816_1"
   ]
  ]
 ],
 "10901": [
  [
   "Voice_Rodion_LCB_10901.json",
   [
    "get_10901_1",
    "lobby_morning_10901_1",
    "lobby_noon_10901_1",
    "lobby_night_10901_1",
    "smalltalk_10901_1",
    "smalltalk_10901_2",
    "smalltalk_10901_3",
    "smalltalk_10901_4",
    "smalltalk_10901_5",
    "neglect_10901_1",
    "formation_10901_1",
    "battleentry_10901_1",
    "battle_select_10901_1",
    "battle_endcommand_10901_1",
    "battle_enemy_break_10901_1",
    "battle_break_10901_1",
    "battle_kill_10901_1",
    "battle_allydead_10901_1",
    "choice_success_p_10901_1",
    "choice_fail_n_10901_1",
    "battle_clear_10901_1",
    "battle_clear_ex_10901_1",
    "battle_defeat_10901_1"
   ]
  ]
 ],
 "10902": [
  [
   "Voice_Rodion_Kurokumo_10902.json",
   [
    "get_10902_1",
    "lobby_morning_10902_1",
    "lobby_noon_10902_1",
    "lobby_night_10902_1",
    "smalltalk_10902_1",
    "smalltalk_10902_2",
    "smalltalk_10902_3",
    "smalltalk_10902_4",
    "smalltalk_10902_5",
    "neglect_10902_1",
    "gacksung_10902_1",
    "formation_10902_1",
    "battleentry_10902_1",
    "battle_select_10902_1",
    "battle_endcommand_10902_1",
    "battle_enemy_break_10902_1",
    "battle_break_10902_1",
    "battle_kill_10902_1",
    "battle_allydead_10902_1",
    "choice_success_p_10902_1",
    "choice_fail_n_10902_1",
    "battle_clear_10902_1",
    "battle_clear_ex_10902_1",
    "battle_defeat_10902_1"
   ]
  ]
 ],
 "10903": [
  [
   "Voice_Rodion_Epi_10903.json",
   [
    "get_10903_1",
    "lobby_morning_10903_1",
    "lobby_noon_10903_1",
    "lobby_night_10903_1",
    "smalltalk_10903_1",
    "smalltalk_10903_2",
    "smalltalk_10903_3",
    "smalltalk_10903_4",
    "smalltalk_10903_5",
    "neglect_10903_1",
    "gacksung_10903_1",
    "formation_10903_1",
    "battleentry_10903_1",
    "battle_select_10903_1",
    "battle_endcommand_10903_1",
    "battle_enemy_break_10903_1",
    "battle_break_10903_1",
    "battle_kill_10903_1",
    "battle_allydead_10903_1",
    "choice_success_p_10903_1",
    "choice_fail_n_10903_1",
    "battle_clear_10903_1",
    "battle_clear_ex_10903_1",
    "battle_defeat_10903_1"
   ]
  ]
 ],
 "10904": [
  [
   "Voice_Rodion_Ncorp_10904.json",
   [
    "get_10904_1",
    "lobby_morning_10904_1",
    "lobby_noon_10904_1",
    "lobby_night_10904_1",
    "smalltalk_10904_1",
    "smalltalk_10904_2",
    "smalltalk_10904_3",
    "smalltalk_10904_4",
    "smalltalk_10904_5",
    "neglect_10904_1",
    "gacksung_10904_1",
    "formation_10904_1",
    "battleentry_10904_1",
    "battle_select_10904_1",
    "battle_endcommand_10904_1",
    "battle_enemy_break_10904_1",
    "battle_break_10904_1",
    "battle_kill_10904_1",
    "battle_dead_10904_1",
    "choice_success_p_10904_2",
    "choice_fail_n_10904_1",
    "battle_clear_10904_1",
    "battle_clear_ex_10904_1",
    "battle_defeat_10904_1"
   ]
  ]
 ],
 "10905": [
  [
   "Voice_Rodion_Kcorp_10905.json",
   [
    "get_10905_1",
    "lobby_morning_10905_1",
    "lobby_noon_10905_1",
    "lobby_night_10905_1",
    "smalltalk_10905_1",
    "smalltalk_10905_2",
    "smalltalk_10905_3",
    "smalltalk_10905_4",
    "smalltalk_10905_5",
    "neglect_10905_1",
    "gacksung_10905_1",
    "formation_10905_1",
    "battleentry_10905_1",
    "battle_select_10905_1",
    "battle_endcommand_10905_1",
    "battle_enemy_break_10905_1",
    "battle_break_10905_1",
    "battle_kill_10905_1",
    "battle_dead_10905_1",
    "choice_success_p_10905_1",
    "choice_fail_n_10905_1",
    "battle_clear_10905_1",
    "battle_clear_ex_10905_1",
    "battle_defeat_10905_1"
   ]
  ]
 ],
 "10906": [
  [
   "Voice_Rodion_Zwei_10906.json",
   [
    "get_10906_1",
    "lobby_morning_10906_1",
    "lobby_noon_10906_1",
    "lobby_night_10906_1",
    "smalltalk_10906_1",
    "smalltalk_10906_2",
    "smalltalk_10906_3",
    "smalltalk_10906_4",
    "smalltalk_10906_5",
    "neglect_10906_1",
    "gacksung_10906_1",
    "formation_10906_1",
    "battleentry_10906_1",
    "battle_select_10906_1",
    "battle_endcommand_10906_1",
    "battle_enemy_break_10906_1",
    "battle_break_10906_1",
    "battle_kill_10906_1",
    "battle_dead_10906_1",
    "choice_success_p_10906_2",
    "choice_fail_n_10906_1",
    "battle_clear_10906_1",
    "battle_clear_ex_10906_1",
    "battle_defeat_10906_1"
   ]
  ]
 ],
 "10907": [
  [
   "Voice_Rodion_Dieci_10907.json",
   [
    "get_10907_1",
    "lobby_morning_10907_1",
    "lobby_noon_10907_1",
    "lobby_night_10907_1",
    "smalltalk_10907_1",
    "smalltalk_10907_2",
    "smalltalk_10907_3",
    "smalltalk_10907_4",
    "smalltalk_10907_5",
    "neglect_10907_1",
    "gacksung_10907_1",
    "formation_10907_1",
    "battleentry_10907_1",
    "battle_select_10907_1",
    "battle_endcommand_10907_1",
    "battle_enemy_break_10907_1",
    "battle_break_10907_1",
    "battle_kill_10907_1",
    "battle_dead_10907_1",
    "choice_success_p_10907_2",
    "choice_fail_n_10907_1",
    "battle_clear_10907_1",
    "battle_clear_ex_10907_1",
    "battle_defeat_10907_1"
   ]
  ]
 ],
 "10908": [
  [
   "Voice_Rodion_LiuAsso4_10908.json",
   [
    "get_10908_1",
    "lobby_morning_10908_1",
    "lobby_noon_10908_1",
    "lobby_night_10908_1",
    "smalltalk_10908_1",
    "smalltalk_10908_2",
    "smalltalk_10908_3",
    "smalltalk_10908_4",
    "smalltalk_10908_5",
    "neglect_10908_1",
    "gacksung_10908_1",
    "formation_10908_1",
    "battleentry_10908_1",
    "battle_select_10908_1",
    "battle_endcommand_10908_1",
    "battle_enemy_break_10908_1",
    "battle_break_10908_1",
    "battle_kill_10908_1",
    "battle_dead_10908_1",
    "choice_success_p_10908_2",
    "choice_fail_n_10908_1",
    "battle_clear_10908_1",
    "battle_clear_ex_10908_1",
    "battle_defeat_10908_1"
   ]
  ]
 ],
 "10909": [
  [
   "Voice_Rodion_Tcorp_10909.json",
   [
    "get_10909_1",
    "lobby_morning_10909_1",
    "lobby_noon_10909_1",
    "lobby_night_10909_1",
    "smalltalk_10909_1",
    "smalltalk_10909_2",
    "smalltalk_10909_3",
    "smalltalk_10909_4",
    "smalltalk_10909_5",
    "neglect_10909_1",
    "gacksung_10909_1",
    "formation_10909_1",
    "battleentry_10909_1",
    "battle_select_10909_1",
    "battle_endcommand_10909_1",
    "battle_enemy_break_10909_1",
    "battle_break_10909_1",
    "battle_kill_10909_1",
    "battle_dead_10909_1",
    "choice_success_p_10909_2",
    "choice_fail_n_10909_1",
    "battle_clear_10909_1",
    "battle_clear_ex_10909_1",
    "battle_defeat_10909_1"
   ]
  ]
 ],
 "10910": [
  [
   "Voice_Rodion_Devjat_10910.json",
   [
    "get_10910_1",
    "lobby_morning_10910_1",
    "lobby_noon_10910_1",
    "lobby_night_10910_1",
    "smalltalk_10910_1",
    "smalltalk_10910_2",
    "smalltalk_10910_3",
    "smalltalk_10910_4",
    "smalltalk_10910_5",
    "neglect_10910_1",
    "gacksung_10910_1",
    "formation_10910_1",
    "formation_10910_2",
    "battleentry_10910_1",
    "battle_select_10910_1",
    "battle_endcommand_10910_1",
    "battle_enemy_break_10910_1",
    "battle_break_10910_1",
    "battle_kill_10910_1",
    "battle_dead_10910_1",
    "battle_dead_10910_2",
    "choice_success_p_10910_2",
    "choice_fail_n_10910_1",
    "battle_clear_10910_1",
    "battle_clear_ex_10910_1",
    "battle_defeat_10910_1"
   ]
  ]
 ],
 "10911": [
  [
   "Voice_Rodion_Bloodfiend_10911.json",
   [
    "get_10911_1",
    "lobby_morning_10911_1",
    "lobby_noon_10911_1",
    "lobby_night_10911_1",
    "smalltalk_10911_1",
    "smalltalk_10911_2",
    "smalltalk_10911_3",
    "smalltalk_10911_4",
    "smalltalk_10911_5",
    "neglect_10911_1",
    "gacksung_10911_1",
    "formation_10911_1",
    "battleentry_10911_1",
    "battle_select_10911_1",
    "battle_endcommand_10911_1",
    "battle_enemy_break_10911_1",
    "battle_break_10911_1",
    "battle_kill_10911_1",
    "battle_dead_10911_1",
    "choice_success_p_10911_2",
    "choice_fail_n_10911_1",
    "battle_clear_10911_1",
    "battle_clear_ex_10911_1",
    "battle_defeat_10911_1"
   ]
  ]
 ],
 "10912": [
  [
   "Voice_Rodion_Blackwater_10912.json",
   [
    "get_10912_1",
    "lobby_morning_10912_1",
    "lobby_noon_10912_1",
    "lobby_night_10912_1",
    "smalltalk_10912_1",
    "smalltalk_10912_2",
    "smalltalk_10912_3",
    "smalltalk_10912_4",
    "smalltalk_10912_5",
    "neglect_10912_1",
    "gacksung_10912_1",
    "formation_10912_1",
    "battleentry_10912_1",
    "battle_select_10912_1",
    "battle_endcommand_10912_1",
    "battle_enemy_break_10912_1",
    "battle_break_10912_1",
    "battle_kill_10912_1",
    "battle_dead_10912_1",
    "choice_success_p_10912_2",
    "choice_fail_n_10912_1",
    "battle_clear_10912_1",
    "battle_clear_ex_10912_1",
    "battle_defeat_10912_1"
   ]
  ]
 ],
 "10913": [
  [
   "Voice_Rodion_LEGO_10913.json",
   [
    "get_10913_1",
    "lobby_morning_10913_1",
    "lobby_noon_10913_1",
    "lobby_night_10913_1",
    "smalltalk_10913_1",
    "smalltalk_10913_2",
    "smalltalk_10913_3",
    "smalltalk_10913_4",
    "smalltalk_10913_5",
    "neglect_10913_1",
    "gacksung_10913_1",
    "formation_10913_1",
    "battleentry_10913_1",
    "battle_select_10913_1",
    "battle_endcommand_10913_1",
    "battle_enemy_break_10913_1",
    "battle_break_10913_1",
    "battle_kill_10913_1",
    "battle_dead_10913_1",
    "choice_success_p_10913_2",
    "choice_fail_n_10913_1",
    "battle_clear_10913_1",
    "battle_clear_ex_10913_1",
    "battle_defeat_10913_1"
   ]
  ]
 ],
 "10914": [
  [
   "Voice_Rodion_RCorp_10914.json",
   [
    "get_10914_1",
    "lobby_morning_10914_1",
    "lobby_noon_10914_1",
    "lobby_night_10914_1",
    "smalltalk_10914_1",
    "smalltalk_10914_2",
    "smalltalk_10914_3",
    "smalltalk_10914_4",
    "smalltalk_10914_5",
    "neglect_10914_1",
    "gacksung_10914_1",
    "formation_10914_1",
    "battleentry_10914_1",
    "battle_select_10914_1",
    "battle_endcommand_10914_1",
    "battle_enemy_break_10914_1",
    "battle_break_10914_1",
    "battle_kill_10914_1",
    "battle_dead_10914_1",
    "choice_success_p_10914_2",
    "choice_fail_n_10914_1",
    "battle_clear_10914_1",
    "battle_clear_ex_10914_1",
    "battle_defeat_10914_1"
   ]
  ]
 ],
 "10915": [
  [
   "Voice_Rodion_Rings_10915.json",
   [
    "get_10915_1",
    "lobby_morning_10915_1",
    "lobby_noon_10915_1",
    "lobby_night_10915_1",
    "smalltalk_10915_1",
    "smalltalk_10915_2",
    "smalltalk_10915_3",
    "smalltalk_10915_4",
    "smalltalk_10915_5",
    "neglect_10915_1",
    "gacksung_10915_1",
    "formation_10915_1",
    "battleentry_10915_1",
    "battle_select_10915_1",
    "battle_endcommand_10915_1",
    "battle_enemy_break_10915_1",
    "battle_break_10915_1",
    "battle_kill_10915_1",
    "battle_dead_10915_1",
    "choice_success_p_10915_2",
    "choice_fail_n_10915_1",
    "battle_clear_10915_1",
    "battle_clear_ex_10915_1",
    "battle_defeat_10915_1"
   ]
  ]
 ],
 "10916": [
  [
   "Voice_Rodion_KumoThumb_10916.json",
   [
    "get_10916_1",
    "lobby_morning_10916_1",
    "lobby_noon_10916_1",
    "lobby_night_10916_1",
    "smalltalk_10916_1",
    "smalltalk_10916_2",
    "smalltalk_10916_3",
    "smalltalk_10916_4",
    "smalltalk_10916_5",
    "neglect_10916_1",
    "gacksung_10916_1",
    "formation_10916_1",
    "battleentry_10916_1",
    "battle_select_10916_1",
    "battle_endcommand_10916_1",
    "battle_enemy_break_10916_1",
    "battle_break_10916_1",
    "battle_kill_10916_1",
    "battle_dead_10916_1",
    "choice_success_p_10916_2",
    "choice_fail_n_10916_1",
    "battle_clear_10916_1",
    "battle_clear_ex_10916_1",
    "battle_defeat_10916_1"
   ]
  ]
 ],
 "10917": [
  [
   "Voice_Rodion_Contem_10917.json",
   [
    "get_10917_1",
    "lobby_morning_10917_1",
    "lobby_noon_10917_1",
    "lobby_night_10917_1",
    "smalltalk_10917_1",
    "smalltalk_10917_2",
    "smalltalk_10917_3",
    "smalltalk_10917_4",
    "smalltalk_10917_5",
    "neglect_10917_1",
    "gacksung_10917_1",
    "formation_10917_1",
    "battleentry_10917_1",
    "battle_select_10917_1",
    "battle_endcommand_10917_1",
    "battle_enemy_break_10917_1",
    "battle_break_10917_1",
    "battle_kill_10917_1",
    "battle_dead_10917_1",
    "choice_success_p_10917_2",
    "choice_fail_n_10917_1",
    "battle_clear_10917_1",
    "battle_clear_ex_10917_1",
    "battle_defeat_10917_1"
   ]
  ]
 ],
 "11001": [
  [
   "Voice_Sinclair_LCB_11001.json",
   [
    "get_11001_1",
    "lobby_morning_11001_1",
    "lobby_noon_11001_1",
    "lobby_night_11001_1",
    "smalltalk_11001_1",
    "smalltalk_11001_2",
    "smalltalk_11001_3",
    "smalltalk_11001_4",
    "smalltalk_11001_5",
    "neglect_11001_1",
    "formation_11001_1",
    "battleentry_11001_1",
    "battle_select_11001_1",
    "battle_endcommand_11001_1",
    "battle_enemy_break_11001_1",
    "battle_break_11001_1",
    "battle_kill_11001_1",
    "battle_allydead_11001_1",
    "choice_success_p_11001_1",
    "choice_fail_n_11001_1",
    "battle_clear_11001_1",
    "battle_clear_ex_11001_1",
    "battle_defeat_11001_1"
   ]
  ]
 ],
 "11002": [
  [
   "Voice_Sinclair_SwordGroup_11002.json",
   [
    "get_11002_1",
    "lobby_morning_11002_1",
    "lobby_noon_11002_1",
    "lobby_night_11002_1",
    "smalltalk_11002_1",
    "smalltalk_11002_2",
    "smalltalk_11002_3",
    "smalltalk_11002_4",
    "smalltalk_11002_5",
    "neglect_11002_1",
    "gacksung_11002_1",
    "formation_11002_1",
    "battleentry_11002_1",
    "battle_select_11002_1",
    "battle_endcommand_11002_1",
    "battle_enemy_break_11002_1",
    "battle_break_11002_1",
    "battle_kill_11002_1",
    "battle_allydead_11002_1",
    "choice_success_p_11002_1",
    "choice_fail_n_11002_1",
    "battle_clear_11002_1",
    "battle_clear_ex_11002_1",
    "battle_defeat_11002_1"
   ]
  ]
 ],
 "11003": [
  [
   "Voice_Sinclair_Zwei_11003.json",
   [
    "get_11003_1",
    "lobby_morning_11003_1",
    "lobby_noon_11003_1",
    "lobby_night_11003_1",
    "smalltalk_11003_1",
    "smalltalk_11003_2",
    "smalltalk_11003_3",
    "smalltalk_11003_4",
    "smalltalk_11003_5",
    "neglect_11003_1",
    "gacksung_11003_1",
    "formation_11003_1",
    "battleentry_11003_1",
    "battle_select_11003_1",
    "battle_endcommand_11003_1",
    "battle_enemy_break_11003_1",
    "battle_break_11003_1",
    "battle_kill_11003_1",
    "battle_allydead_11003_1",
    "choice_success_p_11003_1",
    "choice_fail_n_11003_1",
    "battle_clear_11003_1",
    "battle_clear_ex_11003_1",
    "battle_defeat_11003_1"
   ]
  ]
 ],
 "11004": [
  [
   "Voice_Sinclair_Mariachi_11004.json",
   [
    "get_11004_1",
    "lobby_morning_11004_1",
    "lobby_noon_11004_1",
    "lobby_night_11004_1",
    "smalltalk_11004_1",
    "smalltalk_11004_2",
    "smalltalk_11004_3",
    "smalltalk_11004_4",
    "smalltalk_11004_5",
    "neglect_11004_1",
    "gacksung_11004_1",
    "formation_11004_1",
    "battleentry_11004_1",
    "battle_select_11004_1",
    "battle_endcommand_11004_1",
    "battle_enemy_break_11004_1",
    "battle_break_11004_1",
    "battle_kill_11004_1",
    "battle_allydead_11004_1",
    "choice_success_p_11004_1",
    "choice_fail_n_11004_1",
    "battle_clear_11004_1",
    "battle_clear_ex_11004_1",
    "battle_defeat_11004_1"
   ]
  ]
 ],
 "11005": [
  [
   "Voice_Sinclair_Ncorp_11005.json",
   [
    "get_11005_1",
    "lobby_morning_11005_1",
    "lobby_noon_11005_1",
    "lobby_night_11005_1",
    "smalltalk_11005_1",
    "smalltalk_11005_2",
    "smalltalk_11005_3",
    "smalltalk_11005_4",
    "smalltalk_11005_5",
    "neglect_11005_1",
    "gacksung_11005_1",
    "formation_11005_1",
    "battleentry_11005_1",
    "battle_select_11005_1",
    "battle_endcommand_11005_1",
    "battle_enemy_break_11005_1",
    "battle_break_11005_1",
    "battle_kill_11005_1",
    "battle_dead_11005_1",
    "choice_success_p_11005_1",
    "choice_fail_n_11005_1",
    "battle_clear_11005_1",
    "battle_clear_ex_11005_1",
    "battle_defeat_11005_1"
   ]
  ]
 ],
 "11006": [
  [
   "Voice_Sinclair_LEGO_11006.json",
   [
    "get_11006_1",
    "lobby_morning_11006_1",
    "lobby_noon_11006_1",
    "lobby_night_11006_1",
    "smalltalk_11006_1",
    "smalltalk_11006_2",
    "smalltalk_11006_3",
    "smalltalk_11006_4",
    "smalltalk_11006_5",
    "neglect_11006_1",
    "gacksung_11006_1",
    "formation_11006_1",
    "battleentry_11006_1",
    "battle_select_11006_1",
    "battle_endcommand_11006_1",
    "battle_enemy_break_11006_1",
    "battle_break_11006_1",
    "battle_kill_11006_1",
    "battle_dead_11006_1",
    "choice_success_p_11006_2",
    "choice_fail_n_11006_1",
    "battle_clear_11006_1",
    "battle_clear_ex_11006_1",
    "battle_defeat_11006_1"
   ]
  ]
 ],
 "11007": [
  [
   "Voice_Sinclair_Ucorp_11007.json",
   [
    "get_11007_1",
    "lobby_morning_11007_1",
    "lobby_noon_11007_1",
    "lobby_night_11007_1",
    "smalltalk_11007_1",
    "smalltalk_11007_2",
    "smalltalk_11007_3",
    "smalltalk_11007_4",
    "smalltalk_11007_5",
    "neglect_11007_1",
    "gacksung_11007_1",
    "formation_11007_1",
    "battleentry_11007_1",
    "battle_select_11007_1",
    "battle_endcommand_11007_1",
    "battle_enemy_break_11007_1",
    "battle_break_11007_1",
    "battle_kill_11007_1",
    "battle_dead_11007_1",
    "choice_success_p_11007_2",
    "choice_fail_n_11007_1",
    "battle_clear_11007_1",
    "battle_clear_ex_11007_1",
    "battle_defeat_11007_1"
   ]
  ]
 ],
 "11008": [
  [
   "Voice_Sinclair_Cinq_11008.json",
   [
    "get_11008_1",
    "lobby_morning_11008_1",
    "lobby_noon_11008_1",
    "lobby_night_11008_1",
    "smalltalk_11008_1",
    "smalltalk_11008_2",
    "smalltalk_11008_3",
    "smalltalk_11008_4",
    "smalltalk_11008_5",
    "neglect_11008_1",
    "gacksung_11008_1",
    "formation_11008_1",
    "battleentry_11008_1",
    "battle_select_11008_1",
    "battle_endcommand_11008_1",
    "battle_enemy_break_11008_1",
    "battle_break_11008_1",
    "battle_kill_11008_1",
    "battle_dead_11008_1",
    "choice_success_p_11008_2",
    "choice_fail_n_11008_1",
    "battle_clear_11008_1",
    "battle_clear_ex_11008_1",
    "battle_defeat_11008_1"
   ]
  ]
 ],
 "11009": [
  [
   "Voice_Sinclair_Philip_11009.json",
   [
    "get_11009_1",
    "lobby_morning_11009_1",
    "lobby_noon_11009_1",
    "lobby_night_11009_1",
    "smalltalk_11009_1",
    "smalltalk_11009_2",
    "smalltalk_11009_3",
    "smalltalk_11009_4",
    "smalltalk_11009_5",
    "neglect_11009_1",
    "gacksung_11009_1",
    "formation_11009_1",
    "battleentry_11009_1",
    "battle_select_11009_1",
    "battle_endcommand_11009_1",
    "battle_endcommand_11009_2",
    "battle_enemy_break_11009_1",
    "battle_break_11009_1",
    "battle_kill_11009_1",
    "battle_dead_11009_1",
    "choice_success_p_11009_2",
    "choice_fail_n_11009_1",
    "battle_clear_11009_1",
    "battle_clear_ex_11009_1",
    "battle_defeat_11009_1"
   ]
  ]
 ],
 "11010": [
  [
   "Voice_Sinclair_ZweiWest_11010.json",
   [
    "get_11010_1",
    "lobby_morning_11010_1",
    "lobby_noon_11010_1",
    "lobby_night_11010_1",
    "smalltalk_11010_1",
    "smalltalk_11010_2",
    "smalltalk_11010_3",
    "smalltalk_11010_4",
    "smalltalk_11010_5",
    "neglect_11010_1",
    "gacksung_11010_1",
    "formation_11010_1",
    "battleentry_11010_1",
    "battle_select_11010_1",
    "battle_endcommand_11010_1",
    "battle_enemy_break_11010_1",
    "battle_break_11010_1",
    "battle_kill_11010_1",
    "battle_dead_11010_1",
    "choice_success_p_11010_2",
    "choice_fail_n_11010_1",
    "battle_clear_11010_1",
    "battle_clear_ex_11010_1",
    "battle_defeat_11010_1"
   ]
  ]
 ],
 "11011": [
  [
   "Voice_Sinclair_Devjat_11011.json",
   [
    "get_11011_1",
    "lobby_morning_11011_1",
    "lobby_noon_11011_1",
    "lobby_night_11011_1",
    "smalltalk_11011_1",
    "smalltalk_11011_2",
    "smalltalk_11011_3",
    "smalltalk_11011_4",
    "smalltalk_11011_5",
    "neglect_11011_1",
    "gacksung_11011_1",
    "formation_11011_1",
    "battleentry_11011_1",
    "battle_select_11011_1",
    "battle_endcommand_11011_1",
    "battle_enemy_break_11011_1",
    "battle_break_11011_1",
    "battle_kill_11011_1",
    "battle_dead_11011_1",
    "battle_dead_11011_2",
    "choice_success_p_11011_2",
    "choice_fail_n_11011_1",
    "battle_clear_11011_1",
    "battle_clear_ex_11011_1",
    "battle_defeat_11011_1"
   ]
  ]
 ],
 "11012": [
  [
   "Voice_Sinclair_MiddleFinger_11012.json",
   [
    "get_11012_1",
    "lobby_morning_11012_1",
    "lobby_noon_11012_1",
    "lobby_night_11012_1",
    "smalltalk_11012_1",
    "smalltalk_11012_2",
    "smalltalk_11012_3",
    "smalltalk_11012_4",
    "smalltalk_11012_5",
    "neglect_11012_1",
    "gacksung_11012_1",
    "formation_11012_1",
    "battleentry_11012_1",
    "battle_select_11012_1",
    "battle_endcommand_11012_1",
    "battle_enemy_break_11012_1",
    "battle_break_11012_1",
    "battle_kill_11012_1",
    "battle_dead_11012_1",
    "choice_success_p_11012_2",
    "choice_fail_n_11012_1",
    "battle_clear_11012_1",
    "battle_clear_ex_11012_1",
    "battle_defeat_11012_1"
   ]
  ]
 ],
 "11013": [
  [
   "Voice_Sinclair_Thumb_11013.json",
   [
    "get_11013_1",
    "lobby_morning_11013_1",
    "lobby_noon_11013_1",
    "lobby_night_11013_1",
    "smalltalk_11013_1",
    "smalltalk_11013_2",
    "smalltalk_11013_3",
    "smalltalk_11013_4",
    "smalltalk_11013_5",
    "neglect_11013_1",
    "gacksung_11013_1",
    "formation_11013_1",
    "battleentry_11013_1",
    "battle_select_11013_1",
    "battle_endcommand_11013_1",
    "battle_enemy_break_11013_1",
    "battle_break_11013_1",
    "battle_kill_11013_1",
    "battle_dead_11013_1",
    "choice_success_p_11013_2",
    "choice_fail_n_11013_1",
    "battle_clear_11013_1",
    "battle_clear_ex_11013_1",
    "battle_defeat_11013_1"
   ]
  ]
 ],
 "11014": [
  [
   "Voice_Sinclair_Blackwater_11014.json",
   [
    "get_11014_1",
    "lobby_morning_11014_1",
    "lobby_noon_11014_1",
    "lobby_night_11014_1",
    "smalltalk_11014_1",
    "smalltalk_11014_2",
    "smalltalk_11014_3",
    "smalltalk_11014_4",
    "smalltalk_11014_5",
    "neglect_11014_1",
    "gacksung_11014_1",
    "formation_11014_1",
    "battleentry_11014_1",
    "battle_select_11014_1",
    "battle_endcommand_11014_1",
    "battle_enemy_break_11014_1",
    "battle_break_11014_1",
    "battle_kill_11014_1",
    "battle_dead_11014_1",
    "choice_success_p_11014_2",
    "choice_fail_n_11014_1",
    "battle_clear_11014_1",
    "battle_clear_ex_11014_1",
    "battle_defeat_11014_1"
   ]
  ]
 ],
 "11015": [
  [
   "Voice_Sinclair_KumoPinky_11015.json",
   [
    "get_11015_1",
    "lobby_morning_11015_1",
    "lobby_noon_11015_1",
    "lobby_night_11015_1",
    "smalltalk_11015_1",
    "smalltalk_11015_2",
    "smalltalk_11015_3",
    "smalltalk_11015_4",
    "smalltalk_11015_5",
    "neglect_11015_1",
    "gacksung_11015_1",
    "formation_11015_1",
    "battleentry_11015_1",
    "battle_select_11015_1",
    "battle_endcommand_11015_1",
    "battle_enemy_break_11015_1",
    "battle_break_11015_1",
    "battle_kill_11015_1",
    "battle_dead_11015_1",
    "choice_success_p_11015_2",
    "choice_fail_n_11015_1",
    "battle_clear_11015_1",
    "battle_clear_ex_11015_1",
    "battle_defeat_11015_1"
   ]
  ]
 ],
 "11016": [
  [
   "Voice_Sinclair_Contem_11016.json",
   [
    "get_11016_1",
    "lobby_morning_11016_1",
    "lobby_noon_11016_1",
    "lobby_night_11016_1",
    "smalltalk_11016_1",
    "smalltalk_11016_2",
    "smalltalk_11016_3",
    "smalltalk_11016_4",
    "smalltalk_11016_5",
    "neglect_11016_1",
    "gacksung_11016_1",
    "formation_11016_1",
    "battleentry_11016_1",
    "battle_select_11016_1",
    "battle_select_11016_2",
    "battle_endcommand_11016_1",
    "battle_endcommand_11016_2",
    "battle_enemy_break_11016_1",
    "battle_enemy_break_11016_2",
    "battle_break_11016_1",
    "battle_break_11016_2",
    "battle_kill_11016_1",
    "battle_kill_11016_2",
    "battle_dead_11016_1",
    "battle_dead_11016_2",
    "choice_success_p_11016_2",
    "choice_fail_n_11016_1",
    "battle_clear_11016_1",
    "battle_clear_ex_11016_1",
    "battle_defeat_11016_1"
   ]
  ]
 ],
 "11017": [
  [
   "Voice_Sinclair_Wedge_11017.json",
   [
    "get_11017_1",
    "lobby_morning_11017_1",
    "lobby_noon_11017_1",
    "lobby_night_11017_1",
    "smalltalk_11017_1",
    "smalltalk_11017_2",
    "smalltalk_11017_3",
    "smalltalk_11017_4",
    "smalltalk_11017_5",
    "neglect_11017_1",
    "gacksung_11017_1",
    "formation_11017_1",
    "battleentry_11017_1",
    "battle_select_11017_1",
    "battle_endcommand_11017_1",
    "battle_enemy_break_11017_1",
    "battle_break_11017_1",
    "battle_kill_11017_1",
    "battle_dead_11017_1",
    "choice_success_p_11017_2",
    "choice_fail_n_11017_1",
    "battle_clear_11017_1",
    "battle_clear_ex_11017_1",
    "battle_defeat_11017_1"
   ]
  ]
 ],
 "11101": [
  [
   "Voice_Outis_LCB_11101.json",
   [
    "get_11101_1",
    "lobby_morning_11101_1",
    "lobby_noon_11101_1",
    "lobby_night_11101_1",
    "smalltalk_11101_1",
    "smalltalk_11101_2",
    "smalltalk_11101_3",
    "neglect_11101_1",
    "formation_11101_1",
    "battleentry_11101_1",
    "battle_select_11101_1",
    "battle_endcommand_11101_1",
    "battle_enemy_break_11101_1",
    "battle_break_11101_1",
    "battle_kill_11101_1",
    "battle_allydead_11101_1",
    "choice_success_p_11101_1",
    "choice_fail_n_11101_1",
    "battle_clear_11101_1",
    "battle_clear_ex_11101_1",
    "battle_defeat_11101_1"
   ]
  ]
 ],
 "11102": [
  [
   "Voice_Outis_SwordGroup_11102.json",
   [
    "get_11102_1",
    "lobby_morning_11102_1",
    "lobby_noon_11102_1",
    "lobby_night_11102_1",
    "smalltalk_11102_1",
    "smalltalk_11102_2",
    "smalltalk_11102_3",
    "smalltalk_11102_4",
    "smalltalk_11102_5",
    "neglect_11102_1",
    "gacksung_11102_1",
    "formation_11102_1",
    "battleentry_11102_1",
    "battle_select_11102_1",
    "battle_endcommand_11102_1",
    "battle_enemy_break_11102_1",
    "battle_break_11102_1",
    "battle_kill_11102_1",
    "battle_allydead_11102_1",
    "choice_success_p_11102_1",
    "choice_fail_n_11102_1",
    "battle_clear_11102_1",
    "battle_clear_ex_11102_1",
    "battle_defeat_11102_1"
   ]
  ]
 ],
 "11103": [
  [
   "Voice_Outis_GCorpBoss_11103.json",
   [
    "get_11103_1",
    "lobby_morning_11103_1",
    "lobby_noon_11103_1",
    "lobby_night_11103_1",
    "smalltalk_11103_1",
    "smalltalk_11103_2",
    "smalltalk_11103_3",
    "smalltalk_11103_4",
    "smalltalk_11103_5",
    "neglect_11103_1",
    "gacksung_11103_1",
    "formation_11103_1",
    "battleentry_11103_1",
    "battle_select_11103_1",
    "battle_endcommand_11103_1",
    "battle_enemy_break_11103_1",
    "battle_break_11103_1",
    "battle_kill_11103_1",
    "battle_allydead_11103_1",
    "choice_success_p_11103_2",
    "choice_fail_n_11103_1",
    "battle_clear_11103_1",
    "battle_clear_ex_11103_1",
    "battle_defeat_11103_1"
   ]
  ]
 ],
 "11104": [
  [
   "Voice_Outist_SevenAsso6_11104.json",
   [
    "get_11104_1",
    "lobby_morning_11104_1",
    "lobby_noon_11104_1",
    "lobby_night_11104_1",
    "smalltalk_11104_1",
    "smalltalk_11104_2",
    "smalltalk_11104_3",
    "smalltalk_11104_4",
    "smalltalk_11104_5",
    "neglect_11104_1",
    "gacksung_11104_1",
    "formation_11104_1",
    "battleentry_11104_1",
    "battle_select_11104_1",
    "battle_endcommand_11104_1",
    "battle_enemy_break_11104_1",
    "battle_break_11104_1",
    "battle_kill_11104_1",
    "battle_dead_11104_1",
    "choice_success_p_11104_2",
    "choice_fail_n_11104_1",
    "battle_clear_11104_1",
    "battle_clear_ex_11104_1",
    "battle_defeat_11104_1"
   ]
  ]
 ],
 "11105": [
  [
   "Voice_Outis_Molar_11105.json",
   [
    "get_11105_1",
    "lobby_morning_11105_1",
    "lobby_noon_11105_1",
    "lobby_night_11105_1",
    "smalltalk_11105_1",
    "smalltalk_11105_2",
    "smalltalk_11105_3",
    "smalltalk_11105_4",
    "smalltalk_11105_5",
    "neglect_11105_1",
    "gacksung_11105_1",
    "formation_11105_1",
    "battleentry_11105_1",
    "battle_select_11105_1",
    "battle_endcommand_11105_1",
    "battle_enemy_break_11105_1",
    "battle_break_11105_1",
    "battle_kill_11105_1",
    "battle_dead_11105_1",
    "choice_success_p_11105_2",
    "choice_fail_n_11105_1",
    "battle_clear_11105_1",
    "battle_clear_ex_11105_1",
    "battle_defeat_11105_1"
   ]
  ]
 ],
 "11106": [
  [
   "Voice_Outis_Cinq_11106.json",
   [
    "get_11106_1",
    "lobby_morning_11106_1",
    "lobby_noon_11106_1",
    "lobby_night_11106_1",
    "smalltalk_11106_1",
    "smalltalk_11106_2",
    "smalltalk_11106_3",
    "smalltalk_11106_4",
    "smalltalk_11106_5",
    "neglect_11106_1",
    "gacksung_11106_1",
    "formation_11106_1",
    "battleentry_11106_1",
    "battle_select_11106_1",
    "battle_endcommand_11106_1",
    "battle_enemy_break_11106_1",
    "battle_break_11106_1",
    "battle_kill_11106_1",
    "battle_dead_11106_1",
    "choice_success_p_11106_2",
    "choice_fail_n_11106_1",
    "battle_clear_11106_1",
    "battle_clear_ex_11106_1",
    "battle_defeat_11106_1"
   ]
  ]
 ],
 "11107": [
  [
   "Voice_Outis_LEGO_11107.json",
   [
    "get_11107_1",
    "lobby_morning_11107_1",
    "lobby_noon_11107_1",
    "lobby_night_11107_1",
    "smalltalk_11107_1",
    "smalltalk_11107_2",
    "smalltalk_11107_3",
    "smalltalk_11107_4",
    "smalltalk_11107_5",
    "neglect_11107_1",
    "gacksung_11107_1",
    "formation_11107_1",
    "battleentry_11107_1",
    "battle_select_11107_1",
    "battle_endcommand_11107_1",
    "battle_enemy_break_11107_1",
    "battle_break_11107_1",
    "battle_kill_11107_1",
    "battle_dead_11107_1",
    "choice_success_p_11107_2",
    "choice_fail_n_11107_1",
    "battle_clear_11107_1",
    "battle_clear_ex_11107_1",
    "battle_defeat_11107_1"
   ]
  ]
 ],
 "11108": [
  [
   "Voice_Outis_Butler_11108.json",
   [
    "get_11108_1",
    "lobby_morning_11108_1",
    "lobby_noon_11108_1",
    "lobby_night_11108_1",
    "smalltalk_11108_1",
    "smalltalk_11108_2",
    "smalltalk_11108_3",
    "smalltalk_11108_4",
    "smalltalk_11108_5",
    "neglect_11108_1",
    "gacksung_11108_1",
    "formation_11108_1",
    "battleentry_11108_1",
    "battle_select_11108_1",
    "battle_endcommand_11108_1",
    "battle_enemy_break_11108_1",
    "battle_break_11108_1",
    "battle_kill_11108_1",
    "battle_dead_11108_1",
    "choice_success_p_11108_2",
    "choice_fail_n_11108_1",
    "battle_clear_11108_1",
    "battle_clear_ex_11108_1",
    "battle_defeat_11108_1"
   ]
  ]
 ],
 "11109": [
  [
   "Voice_Outis_Rings_11109.json",
   [
    "get_11109_1",
    "lobby_morning_11109_1",
    "lobby_noon_11109_1",
    "lobby_night_11109_1",
    "smalltalk_11109_1",
    "smalltalk_11109_2",
    "smalltalk_11109_3",
    "smalltalk_11109_4",
    "smalltalk_11109_5",
    "neglect_11109_1",
    "gacksung_11109_1",
    "formation_11109_1",
    "battleentry_11109_1",
    "battle_select_11109_1",
    "battle_endcommand_11109_1",
    "battle_enemy_break_11109_1",
    "battle_break_11109_1",
    "battle_kill_11109_1",
    "battle_dead_11109_1",
    "choice_success_p_11109_2",
    "choice_fail_n_11109_1",
    "battle_clear_11109_1",
    "battle_clear_ex_11109_1",
    "battle_defeat_11109_1"
   ]
  ]
 ],
 "11110": [
  [
   "Voice_Outis_Wcorp_11110.json",
   [
    "get_11110_1",
    "lobby_morning_11110_1",
    "lobby_noon_11110_1",
    "lobby_night_11110_1",
    "smalltalk_11110_1",
    "smalltalk_11110_2",
    "smalltalk_11110_3",
    "smalltalk_11110_4",
    "smalltalk_11110_5",
    "neglect_11110_1",
    "gacksung_11110_1",
    "formation_11110_1",
    "battleentry_11110_1",
    "battle_select_11110_1",
    "battle_endcommand_11110_1",
    "battle_enemy_break_11110_1",
    "battle_break_11110_1",
    "battle_kill_11110_1",
    "battle_dead_11110_1",
    "choice_success_p_11110_2",
    "choice_fail_n_11110_1",
    "battle_clear_11110_1",
    "battle_clear_ex_11110_1",
    "battle_defeat_11110_1"
   ]
  ]
 ],
 "11111": [
  [
   "Voice_Outis_Bloodfiend_11111.json",
   [
    "get_11111_1",
    "lobby_morning_11111_1",
    "lobby_noon_11111_1",
    "lobby_night_11111_1",
    "smalltalk_11111_1",
    "smalltalk_11111_2",
    "smalltalk_11111_3",
    "smalltalk_11111_4",
    "smalltalk_11111_5",
    "neglect_11111_1",
    "gacksung_11111_1",
    "formation_11111_1",
    "battleentry_11111_1",
    "battle_select_11111_1",
    "battle_endcommand_11111_1",
    "battle_enemy_break_11111_1",
    "battle_break_11111_1",
    "battle_kill_11111_1",
    "battle_dead_11111_1",
    "choice_success_p_11111_2",
    "choice_fail_n_11111_1",
    "battle_clear_11111_1",
    "battle_clear_ex_11111_1",
    "battle_defeat_11111_1"
   ]
  ]
 ],
 "11112": [
  [
   "Voice_Outis_Blackwater_11112.json",
   [
    "get_11112_1",
    "lobby_morning_11112_1",
    "lobby_noon_11112_1",
    "lobby_night_11112_1",
    "smalltalk_11112_1",
    "smalltalk_11112_2",
    "smalltalk_11112_3",
    "smalltalk_11112_4",
    "smalltalk_11112_5",
    "neglect_11112_1",
    "gacksung_11112_1",
    "formation_11112_1",
    "battleentry_11112_1",
    "battle_select_11112_1",
    "battle_endcommand_11112_1",
    "battle_enemy_break_11112_1",
    "battle_break_11112_1",
    "battle_kill_11112_1",
    "battle_dead_11112_1",
    "choice_success_p_11112_2",
    "choice_fail_n_11112_1",
    "battle_clear_11112_1",
    "battle_clear_ex_11112_1",
    "battle_defeat_11112_1"
   ]
  ]
 ],
 "11113": [
  [
   "Voice_Outis_TCorp_11113.json",
   [
    "get_11113_1",
    "lobby_morning_11113_1",
    "lobby_noon_11113_1",
    "lobby_night_11113_1",
    "smalltalk_11113_1",
    "smalltalk_11113_2",
    "smalltalk_11113_3",
    "smalltalk_11113_4",
    "smalltalk_11113_5",
    "neglect_11113_1",
    "gacksung_11113_1",
    "formation_11113_1",
    "battleentry_11113_1",
    "battle_select_11113_1",
    "battle_endcommand_11113_1",
    "battle_enemy_break_11113_1",
    "battle_break_11113_1",
    "battle_kill_11113_1",
    "battle_dead_11113_1",
    "choice_success_p_11113_2",
    "choice_fail_n_11113_1",
    "battle_clear_11113_1",
    "battle_clear_ex_11113_1",
    "battle_defeat_11113_1"
   ]
  ]
 ],
 "11114": [
  [
   "Voice_Outis_LCA_11114.json",
   [
    "get_11114_1",
    "lobby_morning_11114_1",
    "lobby_noon_11114_1",
    "lobby_night_11114_1",
    "smalltalk_11114_1",
    "smalltalk_11114_2",
    "smalltalk_11114_3",
    "smalltalk_11114_4",
    "smalltalk_11114_5",
    "neglect_11114_1",
    "gacksung_11114_1",
    "formation_11114_1",
    "battleentry_11114_1",
    "battle_select_11114_1",
    "battle_endcommand_11114_1",
    "battle_enemy_break_11114_1",
    "battle_break_11114_1",
    "battle_kill_11114_1",
    "battle_dead_11114_1",
    "choice_success_p_11114_2",
    "choice_fail_n_11114_1",
    "battle_clear_11114_1",
    "battle_clear_ex_11114_1",
    "battle_defeat_11114_1"
   ]
  ]
 ],
 "11115": [
  [
   "Voice_Outis_KumoMiddle_11115.json",
   [
    "get_11115_1",
    "lobby_morning_11115_1",
    "lobby_noon_11115_1",
    "lobby_night_11115_1",
    "smalltalk_11115_1",
    "smalltalk_11115_2",
    "smalltalk_11115_3",
    "smalltalk_11115_4",
    "smalltalk_11115_5",
    "neglect_11115_1",
    "gacksung_11115_1",
    "formation_11115_1",
    "battleentry_11115_1",
    "battle_select_11115_1",
    "battle_endcommand_11115_1",
    "battle_enemy_break_11115_1",
    "battle_break_11115_1",
    "battle_kill_11115_1",
    "battle_dead_11115_1",
    "choice_success_p_11115_2",
    "choice_fail_n_11115_1",
    "battle_clear_11115_1",
    "battle_clear_ex_11115_1",
    "battle_defeat_11115_1"
   ]
  ]
 ],
 "11116": [
  [
   "Voice_Outis_Wedge_11116.json",
   [
    "get_11116_1",
    "lobby_morning_11116_1",
    "lobby_noon_11116_1",
    "lobby_night_11116_1",
    "smalltalk_11116_1",
    "smalltalk_11116_2",
    "smalltalk_11116_3",
    "smalltalk_11116_4",
    "smalltalk_11116_5",
    "neglect_11116_1",
    "gacksung_11116_1",
    "formation_11116_1",
    "battleentry_11116_1",
    "battle_select_11116_1",
    "battle_endcommand_11116_1",
    "battle_enemy_break_11116_1",
    "battle_break_11116_1",
    "battle_kill_11116_1",
    "battle_dead_11116_1",
    "choice_success_p_11116_2",
    "choice_fail_n_11116_1",
    "battle_clear_11116_1",
    "battle_clear_ex_11116_1",
    "battle_defeat_11116_1"
   ]
  ]
 ],
 "11201": [
  [
   "Voice_Gregor_LCB_11201.json",
   [
    "get_11201_1",
    "lobby_morning_11201_1",
    "lobby_noon_11201_1",
    "lobby_night_11201_1",
    "smalltalk_11201_1",
    "smalltalk_11201_2",
    "smalltalk_11201_3",
    "smalltalk_11201_4",
    "smalltalk_11201_5",
    "neglect_11201_1",
    "formation_11201_1",
    "battleentry_11201_1",
    "battle_select_11201_1",
    "battle_endcommand_11201_1",
    "battle_enemy_break_11201_1",
    "battle_break_11201_1",
    "battle_kill_11201_1",
    "battle_allydead_11201_1",
    "choice_success_p_11201_1",
    "choice_fail_n_11201_1",
    "battle_clear_11201_1",
    "battle_clear_ex_11201_1",
    "battle_defeat_11201_1"
   ]
  ]
 ],
 "11202": [
  [
   "Voice_Gregor_LiuAsso6_11202.json",
   [
    "get_11202_1",
    "lobby_morning_11202_1",
    "lobby_noon_11202_1",
    "lobby_night_11202_1",
    "smalltalk_11202_1",
    "smalltalk_11202_2",
    "smalltalk_11202_3",
    "smalltalk_11202_4",
    "smalltalk_11202_5",
    "neglect_11202_1",
    "gacksung_11202_1",
    "formation_11202_1",
    "battleentry_11202_1",
    "battle_select_11202_1",
    "battle_endcommand_11202_1",
    "battle_break_11202_1",
    "battle_enemy_break_11202_1",
    "battle_kill_11202_1",
    "battle_allydead_11202_1",
    "choice_success_p_11202_1",
    "choice_fail_n_11202_1",
    "battle_clear_11202_1",
    "battle_clear_ex_11202_1",
    "battle_defeat_11202_1"
   ]
  ]
 ],
 "11203": [
  [
   "Voice_Gregor_GCorp_11203.json",
   [
    "get_11203_1",
    "lobby_morning_11203_1",
    "lobby_noon_11203_1",
    "lobby_night_11203_1",
    "smalltalk_11203_1",
    "smalltalk_11203_2",
    "smalltalk_11203_3",
    "smalltalk_11203_4",
    "smalltalk_11203_5",
    "neglect_11203_1",
    "gacksung_11203_1",
    "formation_11203_1",
    "battleentry_11203_1",
    "battle_select_11203_1",
    "battle_endcommand_11203_1",
    "battle_enemy_break_11203_1",
    "battle_break_11203_1",
    "battle_kill_11203_1",
    "battle_allydead_11203_1",
    "choice_success_p_11203_1",
    "choice_fail_n_11203_1",
    "battle_clear_11203_1",
    "battle_clear_ex_11203_1",
    "battle_defeat_11203_1"
   ]
  ]
 ],
 "11204": [
  [
   "Voice_Gregor_23GuCooker_11204.json",
   [
    "get_11204_1",
    "lobby_morning_11204_1",
    "lobby_noon_11204_1",
    "lobby_night_11204_1",
    "smalltalk_11204_1",
    "smalltalk_11204_2",
    "smalltalk_11204_3",
    "smalltalk_11204_4",
    "smalltalk_11204_5",
    "neglect_11204_1",
    "gacksung_11204_1",
    "formation_11204_1",
    "battleentry_11204_1",
    "battle_select_11204_1",
    "battle_endcommand_11204_1",
    "battle_enemy_break_11204_1",
    "battle_break_11204_1",
    "battle_kill_11204_1",
    "battle_dead_11204_1",
    "choice_success_p_11204_1",
    "choice_fail_n_11204_1",
    "battle_clear_11204_1",
    "battle_clear_ex_11204_1",
    "battle_defeat_11204_1"
   ]
  ]
 ],
 "11205": [
  [
   "Voice_Gregor_Kcorp_11205.json",
   [
    "get_11205_1",
    "lobby_morning_11205_1",
    "lobby_noon_11205_1",
    "lobby_night_11205_1",
    "smalltalk_11205_1",
    "smalltalk_11205_2",
    "smalltalk_11205_3",
    "smalltalk_11205_4",
    "smalltalk_11205_5",
    "neglect_11205_1",
    "gacksung_11205_1",
    "formation_11205_1",
    "battleentry_11205_1",
    "battle_select_11205_1",
    "battle_endcommand_11205_1",
    "battle_enemy_break_11205_1",
    "battle_break_11205_1",
    "battle_kill_11205_1",
    "battle_dead_11205_1",
    "choice_success_p_11205_1",
    "choice_fail_n_11205_1",
    "battle_clear_11205_1",
    "battle_clear_ex_11205_1",
    "battle_defeat_11205_1"
   ]
  ]
 ],
 "11206": [
  [
   "Voice_Gregor_Zwei_11206.json",
   [
    "get_11206_1",
    "lobby_morning_11206_1",
    "lobby_noon_11206_1",
    "lobby_night_11206_1",
    "smalltalk_11206_1",
    "smalltalk_11206_2",
    "smalltalk_11206_3",
    "smalltalk_11206_4",
    "smalltalk_11206_5",
    "neglect_11206_1",
    "gacksung_11206_1",
    "formation_11206_1",
    "battleentry_11206_1",
    "battle_select_11206_1",
    "battle_endcommand_11206_1",
    "battle_enemy_break_11206_1",
    "battle_break_11206_1",
    "battle_kill_11206_1",
    "battle_dead_11206_1",
    "choice_success_p_11206_2",
    "choice_fail_n_11206_1",
    "battle_clear_11206_1",
    "battle_clear_ex_11206_1",
    "battle_defeat_11206_1"
   ]
  ]
 ],
 "11207": [
  [
   "Voice_Gregor_Hook_11207.json",
   [
    "get_11207_1",
    "lobby_morning_11207_1",
    "lobby_noon_11207_1",
    "lobby_night_11207_1",
    "smalltalk_11207_1",
    "smalltalk_11207_2",
    "smalltalk_11207_3",
    "smalltalk_11207_4",
    "smalltalk_11207_5",
    "neglect_11207_1",
    "gacksung_11207_1",
    "formation_11207_1",
    "battleentry_11207_1",
    "battle_select_11207_1",
    "battle_endcommand_11207_1",
    "battle_enemy_break_11207_1",
    "battle_break_11207_1",
    "battle_kill_11207_1",
    "battle_dead_11207_1",
    "choice_success_p_11207_2",
    "choice_fail_n_11207_1",
    "battle_clear_11207_1",
    "battle_clear_ex_11207_1",
    "battle_defeat_11207_1"
   ]
  ]
 ],
 "11208": [
  [
   "Voice_Gregor_Kurokumo_11208.json",
   [
    "get_11208_1",
    "lobby_morning_11208_1",
    "lobby_noon_11208_1",
    "lobby_night_11208_1",
    "smalltalk_11208_1",
    "smalltalk_11208_2",
    "smalltalk_11208_3",
    "smalltalk_11208_4",
    "smalltalk_11208_5",
    "neglect_11208_1",
    "gacksung_11208_1",
    "formation_11208_1",
    "battleentry_11208_1",
    "battle_select_11208_1",
    "battle_endcommand_11208_1",
    "battle_enemy_break_11208_1",
    "battle_break_11208_1",
    "battle_kill_11208_1",
    "battle_dead_11208_1",
    "choice_success_p_11208_2",
    "choice_fail_n_11208_1",
    "battle_clear_11208_1",
    "battle_clear_ex_11208_1",
    "battle_defeat_11208_1"
   ]
  ]
 ],
 "11209": [
  [
   "Voice_Gregor_Linton_11209.json",
   [
    "get_11209_1",
    "lobby_morning_11209_1",
    "lobby_noon_11209_1",
    "lobby_night_11209_1",
    "smalltalk_11209_1",
    "smalltalk_11209_2",
    "smalltalk_11209_3",
    "smalltalk_11209_4",
    "smalltalk_11209_5",
    "neglect_11209_1",
    "gacksung_11209_1",
    "formation_11209_1",
    "battleentry_11209_1",
    "battle_select_11209_1",
    "battle_endcommand_11209_1",
    "battle_enemy_break_11209_1",
    "battle_break_11209_1",
    "battle_kill_11209_1",
    "battle_dead_11209_1",
    "choice_success_p_11209_2",
    "choice_fail_n_11209_1",
    "battle_clear_11209_1",
    "battle_clear_ex_11209_1",
    "battle_defeat_11209_1"
   ]
  ]
 ],
 "11210": [
  [
   "Voice_Gregor_Bloodfiend_11210.json",
   [
    "get_11210_1",
    "lobby_morning_11210_1",
    "lobby_noon_11210_1",
    "lobby_night_11210_1",
    "smalltalk_11210_1",
    "smalltalk_11210_2",
    "smalltalk_11210_3",
    "smalltalk_11210_4",
    "smalltalk_11210_5",
    "neglect_11210_1",
    "gacksung_11210_1",
    "formation_11210_1",
    "battleentry_11210_1",
    "battle_select_11210_1",
    "battle_endcommand_11210_1",
    "battle_enemy_break_11210_1",
    "battle_break_11210_1",
    "battle_kill_11210_1",
    "battle_dead_11210_1",
    "choice_success_p_11210_2",
    "choice_fail_n_11210_1",
    "battle_clear_11210_1",
    "battle_clear_ex_11210_1",
    "battle_defeat_11210_1"
   ]
  ]
 ],
 "11211": [
  [
   "Voice_Gregor_Firepunch_11211.json",
   [
    "get_11211_1",
    "lobby_morning_11211_1",
    "lobby_noon_11211_1",
    "lobby_night_11211_1",
    "smalltalk_11211_1",
    "smalltalk_11211_2",
    "smalltalk_11211_3",
    "smalltalk_11211_4",
    "smalltalk_11211_5",
    "neglect_11211_1",
    "gacksung_11211_1",
    "formation_11211_1",
    "battleentry_11211_1",
    "battle_select_11211_1",
    "battle_endcommand_11211_1",
    "battle_enemy_break_11211_1",
    "battle_break_11211_1",
    "battle_kill_11211_1",
    "battle_dead_11211_1",
    "choice_success_p_11211_2",
    "choice_fail_n_11211_1",
    "battle_clear_11211_1",
    "battle_clear_ex_11211_1",
    "battle_defeat_11211_1"
   ]
  ]
 ],
 "11212": [
  [
   "Voice_Gregor_Blackwater_11212.json",
   [
    "get_11212_1",
    "lobby_morning_11212_1",
    "lobby_noon_11212_1",
    "lobby_night_11212_1",
    "smalltalk_11212_1",
    "smalltalk_11212_2",
    "smalltalk_11212_3",
    "smalltalk_11212_4",
    "smalltalk_11212_5",
    "neglect_11212_1",
    "gacksung_11212_1",
    "formation_11212_1",
    "battleentry_11212_1",
    "battle_select_11212_1",
    "battle_endcommand_11212_1",
    "battle_enemy_break_11212_1",
    "battle_break_11212_1",
    "battle_kill_11212_1",
    "battle_dead_11212_1",
    "choice_success_p_11212_2",
    "choice_fail_n_11212_1",
    "battle_clear_11212_1",
    "battle_clear_ex_11212_1",
    "battle_defeat_11212_1"
   ]
  ]
 ],
 "11213": [
  [
   "Voice_Gregor_Capitano_11213.json",
   [
    "get_11213_1",
    "lobby_morning_11213_1",
    "lobby_noon_11213_1",
    "lobby_night_11213_1",
    "smalltalk_11213_1",
    "smalltalk_11213_2",
    "smalltalk_11213_3",
    "smalltalk_11213_4",
    "smalltalk_11213_5",
    "neglect_11213_1",
    "gacksung_11213_1",
    "formation_11213_1",
    "battleentry_11213_1",
    "battle_select_11213_1",
    "battle_endcommand_11213_1",
    "battle_enemy_break_11213_1",
    "battle_break_11213_1",
    "battle_kill_11213_1",
    "battle_dead_11213_1",
    "choice_success_p_11213_2",
    "choice_fail_n_11213_1",
    "battle_clear_11213_1",
    "battle_clear_ex_11213_1",
    "battle_defeat_11213_1"
   ]
  ]
 ],
 "11214": [
  [
   "Voice_Gregor_LCELamp_11214.json",
   [
    "get_11214_1",
    "lobby_morning_11214_1",
    "lobby_noon_11214_1",
    "lobby_night_11214_1",
    "smalltalk_11214_1",
    "smalltalk_11214_2",
    "smalltalk_11214_3",
    "smalltalk_11214_4",
    "smalltalk_11214_5",
    "neglect_11214_1",
    "gacksung_11214_1",
    "formation_11214_1",
    "battleentry_11214_1",
    "battle_select_11214_1",
    "battle_endcommand_11214_1",
    "battle_enemy_break_11214_1",
    "battle_break_11214_1",
    "battle_kill_11214_1",
    "battle_dead_11214_1",
    "choice_success_p_11214_2",
    "choice_fail_n_11214_1",
    "battle_clear_11214_1",
    "battle_clear_ex_11214_1",
    "battle_defeat_11214_1"
   ]
  ]
 ],
 "11215": [
  [
   "Voice_Gregor_LCE_11215.json",
   [
    "get_11215_1",
    "lobby_morning_11215_1",
    "lobby_noon_11215_1",
    "lobby_night_11215_1",
    "smalltalk_11215_1",
    "smalltalk_11215_2",
    "smalltalk_11215_3",
    "smalltalk_11215_4",
    "smalltalk_11215_5",
    "neglect_11215_1",
    "gacksung_11215_1",
    "formation_11215_1",
    "battleentry_11215_1",
    "battle_select_11215_1",
    "battle_endcommand_11215_1",
    "battle_enemy_break_11215_1",
    "battle_break_11215_1",
    "battle_kill_11215_1",
    "battle_dead_11215_1",
    "choice_success_p_11215_2",
    "choice_fail_n_11215_1",
    "battle_clear_11215_1",
    "battle_clear_ex_11215_1",
    "battle_defeat_11215_1"
   ]
  ]
 ],
 "11216": [
  [
   "Voice_Gregor_Dawn_11216.json",
   [
    "get_11216_1",
    "lobby_morning_11216_1",
    "lobby_noon_11216_1",
    "lobby_night_11216_1",
    "smalltalk_11216_1",
    "smalltalk_11216_2",
    "smalltalk_11216_3",
    "smalltalk_11216_4",
    "smalltalk_11216_5",
    "neglect_11216_1",
    "gacksung_11216_1",
    "formation_11216_1",
    "battleentry_11216_1",
    "battle_select_11216_1",
    "battle_endcommand_11216_1",
    "battle_enemy_break_11216_1",
    "battle_break_11216_1",
    "battle_kill_11216_1",
    "battle_dead_11216_1",
    "choice_success_p_11216_2",
    "choice_fail_n_11216_1",
    "battle_clear_11216_1",
    "battle_clear_ex_11216_1",
    "battle_defeat_11216_1"
   ]
  ]
 ],
 "11217": [
  [
   "Voice_Gregor_Contem_11217.json",
   [
    "get_11217_1",
    "lobby_morning_11217_1",
    "lobby_noon_11217_1",
    "lobby_night_11217_1",
    "smalltalk_11217_1",
    "smalltalk_11217_2",
    "smalltalk_11217_3",
    "smalltalk_11217_4",
    "smalltalk_11217_5",
    "neglect_11217_1",
    "gacksung_11217_1",
    "formation_11217_1",
    "battleentry_11217_1",
    "battle_select_11217_1",
    "battle_endcommand_11217_1",
    "battle_enemy_break_11217_1",
    "battle_break_11217_1",
    "battle_kill_11217_1",
    "battle_dead_11217_1",
    "choice_success_p_11217_2",
    "choice_fail_n_11217_1",
    "battle_clear_11217_1",
    "battle_clear_ex_11217_1",
    "battle_defeat_11217_1"
   ]
  ]
 ]
}
_LIMITS={
 "battle_clear_10111_1": 22,
 "battle_clear_10113_1": 22,
 "battle_clear_10114_1": 22,
 "battle_clear_10115_1": 21,
 "battle_clear_10116_1": 30,
 "battle_clear_10117_1": 30,
 "battle_clear_10214_1": 22,
 "battle_clear_10215_1": 27,
 "battle_clear_10313_1": 26,
 "battle_clear_10314_1": 32,
 "battle_clear_10315_1": 25,
 "battle_clear_10407_1": 19,
 "battle_clear_10412_1": 23,
 "battle_clear_10413_1": 27,
 "battle_clear_10414_1": 32,
 "battle_clear_10415_1": 28,
 "battle_clear_10512_1": 20,
 "battle_clear_10513_1": 19,
 "battle_clear_10514_1": 35,
 "battle_clear_10515_1": 20,
 "battle_clear_10613_1": 26,
 "battle_clear_10614_1": 28,
 "battle_clear_10615_1": 25,
 "battle_clear_10616_1": 24,
 "battle_clear_10617_1": 22,
 "battle_clear_10713_1": 19,
 "battle_clear_10714_1": 23,
 "battle_clear_10715_1": 26,
 "battle_clear_10716_1": 26,
 "battle_clear_10812_1": 21,
 "battle_clear_10813_1": 24,
 "battle_clear_10814_1": 20,
 "battle_clear_10816_1": 25,
 "battle_clear_10911_1": 21,
 "battle_clear_10913_1": 19,
 "battle_clear_10915_1": 26,
 "battle_clear_10916_1": 29,
 "battle_clear_10917_1": 21,
 "battle_clear_11012_1": 22,
 "battle_clear_11015_1": 22,
 "battle_clear_11016_1": 28,
 "battle_clear_11113_1": 30,
 "battle_clear_11114_1": 19,
 "battle_clear_11115_1": 19,
 "battle_clear_11116_1": 21,
 "battle_clear_11213_1": 25,
 "battle_clear_11214_1": 21,
 "battle_clear_11215_1": 23,
 "battle_clear_11216_1": 24,
 "battle_clear_11217_1": 34,
 "battle_clear_ex_10110_1": 21,
 "battle_clear_ex_10111_1": 20,
 "battle_clear_ex_10113_1": 26,
 "battle_clear_ex_10114_1": 34,
 "battle_clear_ex_10115_1": 21,
 "battle_clear_ex_10117_1": 23,
 "battle_clear_ex_10213_1": 21,
 "battle_clear_ex_10214_1": 22,
 "battle_clear_ex_10215_1": 21,
 "battle_clear_ex_10216_1": 22,
 "battle_clear_ex_10309_1": 21,
 "battle_clear_ex_10310_1": 24,
 "battle_clear_ex_10311_1": 19,
 "battle_clear_ex_10314_1": 24,
 "battle_clear_ex_10410_1": 19,
 "battle_clear_ex_10412_1": 27,
 "battle_clear_ex_10413_1": 25,
 "battle_clear_ex_10414_1": 22,
 "battle_clear_ex_10512_1": 20,
 "battle_clear_ex_10513_1": 19,
 "battle_clear_ex_10514_1": 29,
 "battle_clear_ex_10515_1": 29,
 "battle_clear_ex_10612_1": 21,
 "battle_clear_ex_10613_1": 27,
 "battle_clear_ex_10614_1": 28,
 "battle_clear_ex_10615_1": 19,
 "battle_clear_ex_10616_1": 21,
 "battle_clear_ex_10707_1": 19,
 "battle_clear_ex_10710_1": 25,
 "battle_clear_ex_10713_1": 19,
 "battle_clear_ex_10714_1": 27,
 "battle_clear_ex_10715_1": 24,
 "battle_clear_ex_10716_1": 32,
 "battle_clear_ex_10810_1": 19,
 "battle_clear_ex_10811_1": 20,
 "battle_clear_ex_10812_1": 19,
 "battle_clear_ex_10813_1": 19,
 "battle_clear_ex_10814_1": 26,
 "battle_clear_ex_10815_1": 26,
 "battle_clear_ex_10816_1": 26,
 "battle_clear_ex_10911_1": 22,
 "battle_clear_ex_10912_1": 23,
 "battle_clear_ex_10913_1": 20,
 "battle_clear_ex_10914_1": 21,
 "battle_clear_ex_10915_1": 29,
 "battle_clear_ex_10917_1": 26,
 "battle_clear_ex_11012_1": 19,
 "battle_clear_ex_11014_1": 27,
 "battle_clear_ex_11015_1": 24,
 "battle_clear_ex_11112_1": 21,
 "battle_clear_ex_11113_1": 20,
 "battle_clear_ex_11114_1": 26,
 "battle_clear_ex_11116_1": 25,
 "battle_clear_ex_11210_1": 21,
 "battle_clear_ex_11213_1": 24,
 "battle_clear_ex_11215_1": 38,
 "battle_clear_ex_11216_1": 25,
 "battle_clear_ex_11217_1": 33,
 "battle_dead_11011_2": 19,
 "battle_dead_11015_1": 19,
 "battle_defeat_10110_1": 21,
 "battle_defeat_10111_1": 19,
 "battle_defeat_10112_1": 21,
 "battle_defeat_10113_1": 19,
 "battle_defeat_10114_1": 27,
 "battle_defeat_10115_1": 36,
 "battle_defeat_10117_1": 40,
 "battle_defeat_10213_1": 25,
 "battle_defeat_10214_1": 35,
 "battle_defeat_10215_1": 23,
 "battle_defeat_10310_1": 19,
 "battle_defeat_10311_1": 21,
 "battle_defeat_10312_1": 26,
 "battle_defeat_10313_1": 33,
 "battle_defeat_10315_1": 19,
 "battle_defeat_10316_1": 24,
 "battle_defeat_10408_1": 21,
 "battle_defeat_10410_1": 21,
 "battle_defeat_10412_1": 22,
 "battle_defeat_10413_1": 21,
 "battle_defeat_10414_1": 30,
 "battle_defeat_10415_1": 43,
 "battle_defeat_10512_1": 25,
 "battle_defeat_10513_1": 20,
 "battle_defeat_10514_1": 26,
 "battle_defeat_10515_1": 33,
 "battle_defeat_10613_1": 26,
 "battle_defeat_10614_1": 29,
 "battle_defeat_10615_1": 28,
 "battle_defeat_10616_1": 25,
 "battle_defeat_10712_1": 19,
 "battle_defeat_10714_1": 21,
 "battle_defeat_10715_1": 32,
 "battle_defeat_10811_1": 19,
 "battle_defeat_10812_1": 25,
 "battle_defeat_10813_1": 22,
 "battle_defeat_10815_1": 28,
 "battle_defeat_10816_1": 29,
 "battle_defeat_10911_1": 19,
 "battle_defeat_10913_1": 20,
 "battle_defeat_10914_1": 35,
 "battle_defeat_10915_1": 27,
 "battle_defeat_10917_1": 27,
 "battle_defeat_11012_1": 20,
 "battle_defeat_11014_1": 21,
 "battle_defeat_11015_1": 26,
 "battle_defeat_11017_1": 24,
 "battle_defeat_11111_1": 19,
 "battle_defeat_11112_1": 20,
 "battle_defeat_11114_1": 21,
 "battle_defeat_11116_1": 22,
 "battle_defeat_11213_1": 32,
 "battle_defeat_11216_1": 23,
 "battle_defeat_11217_1": 35,
 "gacksung_10104_1": 20,
 "gacksung_10114_1": 27,
 "gacksung_10115_1": 27,
 "gacksung_10117_1": 22,
 "gacksung_10208_1": 19,
 "gacksung_10213_1": 22,
 "gacksung_10214_1": 19,
 "gacksung_10310_1": 27,
 "gacksung_10312_1": 21,
 "gacksung_10314_1": 19,
 "gacksung_10315_1": 20,
 "gacksung_10406_1": 20,
 "gacksung_10407_1": 19,
 "gacksung_10412_1": 20,
 "gacksung_10413_1": 23,
 "gacksung_10414_1": 22,
 "gacksung_10415_1": 23,
 "gacksung_10416_1": 19,
 "gacksung_10512_1": 19,
 "gacksung_10514_1": 20,
 "gacksung_10515_1": 32,
 "gacksung_10613_1": 30,
 "gacksung_10616_1": 19,
 "gacksung_10710_1": 20,
 "gacksung_10715_1": 23,
 "gacksung_10814_1": 21,
 "gacksung_10815_1": 27,
 "gacksung_10913_1": 19,
 "gacksung_10915_1": 32,
 "gacksung_10916_1": 29,
 "gacksung_11011_1": 19,
 "gacksung_11014_1": 19,
 "gacksung_11016_1": 25,
 "gacksung_11113_1": 19,
 "gacksung_11114_1": 19,
 "gacksung_11213_1": 27,
 "gacksung_11214_1": 22,
 "gacksung_11215_1": 26,
 "gacksung_11216_1": 23,
 "gacksung_11217_1": 23,
 "get_10111_1": 20,
 "get_10113_1": 21,
 "get_10114_1": 27,
 "get_10115_1": 19,
 "get_10116_1": 21,
 "get_10216_1": 20,
 "get_10312_1": 19,
 "get_10315_1": 25,
 "get_10316_1": 21,
 "get_10406_1": 23,
 "get_10413_1": 20,
 "get_10415_1": 31,
 "get_10416_1": 21,
 "get_10515_1": 21,
 "get_10612_1": 20,
 "get_10613_1": 22,
 "get_10617_1": 22,
 "get_10710_1_A": 21,
 "get_10713_1": 19,
 "get_10714_1": 19,
 "get_10715_1": 22,
 "get_10716_1": 28,
 "get_10717_1": 21,
 "get_10814_1": 22,
 "get_10815_1": 22,
 "get_10816_1": 21,
 "get_10914_1": 20,
 "get_10916_1": 29,
 "get_10917_1": 23,
 "get_11015_1": 21,
 "get_11016_1": 20,
 "get_11017_1": 21,
 "get_11212_1": 19,
 "get_11214_1": 20,
 "get_11216_1": 21,
 "get_11217_1": 21,
 "lobby_morning_10111_1": 19,
 "lobby_morning_10112_1": 24,
 "lobby_morning_10113_1": 28,
 "lobby_morning_10114_1": 26,
 "lobby_morning_10115_1": 30,
 "lobby_morning_10116_1": 30,
 "lobby_morning_10117_1": 24,
 "lobby_morning_10213_1": 22,
 "lobby_morning_10216_1": 23,
 "lobby_morning_10308_1": 20,
 "lobby_morning_10310_1": 23,
 "lobby_morning_10311_1": 21,
 "lobby_morning_10312_1": 25,
 "lobby_morning_10313_1": 28,
 "lobby_morning_10314_1": 26,
 "lobby_morning_10315_1": 22,
 "lobby_morning_10316_1": 32,
 "lobby_morning_10412_1": 27,
 "lobby_morning_10413_1": 29,
 "lobby_morning_10414_1": 30,
 "lobby_morning_10415_1": 37,
 "lobby_morning_10510_1": 20,
 "lobby_morning_10512_1": 29,
 "lobby_morning_10513_1": 20,
 "lobby_morning_10514_1": 25,
 "lobby_morning_10515_1": 28,
 "lobby_morning_10612_1": 19,
 "lobby_morning_10613_1": 28,
 "lobby_morning_10614_1": 20,
 "lobby_morning_10615_1": 27,
 "lobby_morning_10616_1": 30,
 "lobby_morning_10617_1": 24,
 "lobby_morning_10710_1": 22,
 "lobby_morning_10713_1": 23,
 "lobby_morning_10714_1": 19,
 "lobby_morning_10715_1": 28,
 "lobby_morning_10716_1": 30,
 "lobby_morning_10809_1": 21,
 "lobby_morning_10811_1": 26,
 "lobby_morning_10812_1": 25,
 "lobby_morning_10813_1": 27,
 "lobby_morning_10814_1": 20,
 "lobby_morning_10815_1": 27,
 "lobby_morning_10816_1": 20,
 "lobby_morning_10910_1": 21,
 "lobby_morning_10911_1": 28,
 "lobby_morning_10915_1": 22,
 "lobby_morning_10916_1": 21,
 "lobby_morning_10917_1": 27,
 "lobby_morning_11015_1": 26,
 "lobby_morning_11016_1": 29,
 "lobby_morning_11017_1": 32,
 "lobby_morning_11105_1": 19,
 "lobby_morning_11114_1": 23,
 "lobby_morning_11115_1": 31,
 "lobby_morning_11116_1": 19,
 "lobby_morning_11210_1": 19,
 "lobby_morning_11211_1": 25,
 "lobby_morning_11212_1": 26,
 "lobby_morning_11213_1": 19,
 "lobby_morning_11214_1": 19,
 "lobby_morning_11215_1": 22,
 "lobby_morning_11216_1": 22,
 "lobby_morning_11217_1": 28,
 "lobby_night_10104_1": 23,
 "lobby_night_10105_1": 21,
 "lobby_night_10106_1": 24,
 "lobby_night_10108_1": 20,
 "lobby_night_10109_1": 21,
 "lobby_night_10111_1": 28,
 "lobby_night_10113_1": 22,
 "lobby_night_10114_1": 21,
 "lobby_night_10115_1": 20,
 "lobby_night_10116_1": 32,
 "lobby_night_10117_1": 22,
 "lobby_night_10211_1": 24,
 "lobby_night_10212_1": 19,
 "lobby_night_10213_1": 20,
 "lobby_night_10214_1": 23,
 "lobby_night_10215_1": 33,
 "lobby_night_10216_1": 39,
 "lobby_night_10309_1": 22,
 "lobby_night_10310_1": 23,
 "lobby_night_10311_1": 24,
 "lobby_night_10312_1": 28,
 "lobby_night_10313_1": 42,
 "lobby_night_10314_1": 34,
 "lobby_night_10315_1": 25,
 "lobby_night_10316_1": 30,
 "lobby_night_10407_1": 25,
 "lobby_night_10412_1": 24,
 "lobby_night_10413_1": 22,
 "lobby_night_10414_1": 26,
 "lobby_night_10415_1": 28,
 "lobby_night_10416_1": 32,
 "lobby_night_10512_1": 28,
 "lobby_night_10513_1": 24,
 "lobby_night_10514_1": 26,
 "lobby_night_10515_1": 31,
 "lobby_night_10607_1": 19,
 "lobby_night_10609_1": 19,
 "lobby_night_10611_1": 21,
 "lobby_night_10612_1": 20,
 "lobby_night_10613_1": 27,
 "lobby_night_10614_1": 46,
 "lobby_night_10615_1": 20,
 "lobby_night_10616_1": 21,
 "lobby_night_10617_1": 28,
 "lobby_night_10707_1": 19,
 "lobby_night_10710_1": 20,
 "lobby_night_10710_1_A": 25,
 "lobby_night_10712_1": 26,
 "lobby_night_10714_1": 31,
 "lobby_night_10715_1": 30,
 "lobby_night_10716_1": 19,
 "lobby_night_10717_1": 29,
 "lobby_night_10809_1": 19,
 "lobby_night_10811_1": 21,
 "lobby_night_10813_1": 26,
 "lobby_night_10814_1": 26,
 "lobby_night_10815_1": 27,
 "lobby_night_10816_1": 27,
 "lobby_night_10911_1": 27,
 "lobby_night_10913_1": 21,
 "lobby_night_10915_1": 25,
 "lobby_night_10916_1": 36,
 "lobby_night_10917_1": 27,
 "lobby_night_11008_1": 20,
 "lobby_night_11012_1": 26,
 "lobby_night_11013_1": 22,
 "lobby_night_11014_1": 20,
 "lobby_night_11015_1": 27,
 "lobby_night_11016_1": 23,
 "lobby_night_11017_1": 30,
 "lobby_night_11105_1": 19,
 "lobby_night_11111_1": 23,
 "lobby_night_11112_1": 20,
 "lobby_night_11114_1": 19,
 "lobby_night_11115_1": 26,
 "lobby_night_11208_1": 20,
 "lobby_night_11210_1": 26,
 "lobby_night_11211_1": 30,
 "lobby_night_11212_1": 27,
 "lobby_night_11213_1": 32,
 "lobby_night_11215_1": 24,
 "lobby_night_11216_1": 38,
 "lobby_night_11217_1": 32,
 "lobby_noon_10104_1": 19,
 "lobby_noon_10106_1": 21,
 "lobby_noon_10108_1": 20,
 "lobby_noon_10109_1": 21,
 "lobby_noon_10110_1": 21,
 "lobby_noon_10111_1": 23,
 "lobby_noon_10112_1": 23,
 "lobby_noon_10113_1": 19,
 "lobby_noon_10114_1": 30,
 "lobby_noon_10115_1": 34,
 "lobby_noon_10116_1": 29,
 "lobby_noon_10117_1": 28,
 "lobby_noon_10205_1": 26,
 "lobby_noon_10207_1": 20,
 "lobby_noon_10208_1": 19,
 "lobby_noon_10213_1": 23,
 "lobby_noon_10214_1": 30,
 "lobby_noon_10215_1": 26,
 "lobby_noon_10216_1": 32,
 "lobby_noon_10309_1": 24,
 "lobby_noon_10310_1": 24,
 "lobby_noon_10311_1": 22,
 "lobby_noon_10312_1": 29,
 "lobby_noon_10313_1": 39,
 "lobby_noon_10314_1": 27,
 "lobby_noon_10315_1": 23,
 "lobby_noon_10316_1": 38,
 "lobby_noon_10407_1": 19,
 "lobby_noon_10408_1": 21,
 "lobby_noon_10409_1": 19,
 "lobby_noon_10410_1": 20,
 "lobby_noon_10411_1": 20,
 "lobby_noon_10412_1": 25,
 "lobby_noon_10413_1": 24,
 "lobby_noon_10414_1": 22,
 "lobby_noon_10415_1": 34,
 "lobby_noon_10416_1": 22,
 "lobby_noon_10508_1": 21,
 "lobby_noon_10509_1": 19,
 "lobby_noon_10510_1": 22,
 "lobby_noon_10511_1": 19,
 "lobby_noon_10512_1": 26,
 "lobby_noon_10513_1": 21,
 "lobby_noon_10514_1": 19,
 "lobby_noon_10515_1": 24,
 "lobby_noon_10609_1": 19,
 "lobby_noon_10611_1": 24,
 "lobby_noon_10612_1": 22,
 "lobby_noon_10613_1": 34,
 "lobby_noon_10614_1": 34,
 "lobby_noon_10615_1": 22,
 "lobby_noon_10616_1": 24,
 "lobby_noon_10617_1": 30,
 "lobby_noon_10706_1": 25,
 "lobby_noon_10708_1": 20,
 "lobby_noon_10710_1": 20,
 "lobby_noon_10711_1": 19,
 "lobby_noon_10712_1": 26,
 "lobby_noon_10713_1": 27,
 "lobby_noon_10714_1": 28,
 "lobby_noon_10715_1": 27,
 "lobby_noon_10716_1": 24,
 "lobby_noon_10717_1": 24,
 "lobby_noon_10805_1": 19,
 "lobby_noon_10809_1": 24,
 "lobby_noon_10811_1": 21,
 "lobby_noon_10813_1": 28,
 "lobby_noon_10814_1": 22,
 "lobby_noon_10815_1": 27,
 "lobby_noon_10816_1": 28,
 "lobby_noon_10909_1": 23,
 "lobby_noon_10910_1": 20,
 "lobby_noon_10911_1": 25,
 "lobby_noon_10913_1": 21,
 "lobby_noon_10914_1": 21,
 "lobby_noon_10915_1": 24,
 "lobby_noon_10916_1": 30,
 "lobby_noon_10917_1": 23,
 "lobby_noon_11007_1": 20,
 "lobby_noon_11011_1": 19,
 "lobby_noon_11015_1": 27,
 "lobby_noon_11016_1": 27,
 "lobby_noon_11017_1": 38,
 "lobby_noon_11106_1": 20,
 "lobby_noon_11107_1": 21,
 "lobby_noon_11110_1": 20,
 "lobby_noon_11111_1": 22,
 "lobby_noon_11113_1": 22,
 "lobby_noon_11114_1": 23,
 "lobby_noon_11115_1": 29,
 "lobby_noon_11116_1": 20,
 "lobby_noon_11207_1": 20,
 "lobby_noon_11210_1": 19,
 "lobby_noon_11211_1": 32,
 "lobby_noon_11212_1": 28,
 "lobby_noon_11213_1": 35,
 "lobby_noon_11214_1": 22,
 "lobby_noon_11215_1": 26,
 "lobby_noon_11216_1": 22,
 "lobby_noon_11217_1": 32,
 "neglect_10114_1": 19,
 "neglect_10115_1": 27,
 "neglect_10116_1": 36,
 "neglect_10117_1": 20,
 "neglect_10312_1": 21,
 "neglect_10313_1": 24,
 "neglect_10514_1": 27,
 "neglect_10613_1": 21,
 "neglect_10713_1": 24,
 "neglect_10715_1": 24,
 "neglect_10911_1": 21,
 "neglect_11011_1": 21,
 "neglect_11015_1": 22,
 "neglect_11113_1": 25,
 "neglect_11115_1": 21,
 "neglect_11204_1": 21,
 "neglect_11206_1": 20,
 "neglect_11210_1": 20,
 "neglect_11213_1": 27,
 "smalltalk_10102_4": 19,
 "smalltalk_10103_4": 20,
 "smalltalk_10104_1": 21,
 "smalltalk_10104_2": 24,
 "smalltalk_10104_3": 23,
 "smalltalk_10105_1": 19,
 "smalltalk_10105_2": 23,
 "smalltalk_10105_3": 21,
 "smalltalk_10105_4": 25,
 "smalltalk_10105_5": 20,
 "smalltalk_10106_1": 20,
 "smalltalk_10106_2": 19,
 "smalltalk_10106_3": 26,
 "smalltalk_10106_4": 24,
 "smalltalk_10106_5": 22,
 "smalltalk_10107_3": 21,
 "smalltalk_10108_2": 20,
 "smalltalk_10108_4": 21,
 "smalltalk_10109_1": 22,
 "smalltalk_10109_2": 28,
 "smalltalk_10109_3": 23,
 "smalltalk_10109_4": 23,
 "smalltalk_10109_5": 23,
 "smalltalk_10110_1": 23,
 "smalltalk_10110_2": 25,
 "smalltalk_10110_4": 33,
 "smalltalk_10110_5": 31,
 "smalltalk_10111_1": 26,
 "smalltalk_10111_2": 25,
 "smalltalk_10111_3": 26,
 "smalltalk_10111_4": 30,
 "smalltalk_10111_5": 28,
 "smalltalk_10112_1": 29,
 "smalltalk_10112_2": 23,
 "smalltalk_10112_3": 26,
 "smalltalk_10112_4": 22,
 "smalltalk_10112_5": 21,
 "smalltalk_10113_1": 36,
 "smalltalk_10113_2": 30,
 "smalltalk_10113_3": 27,
 "smalltalk_10113_4": 30,
 "smalltalk_10113_5": 29,
 "smalltalk_10114_1": 27,
 "smalltalk_10114_2": 31,
 "smalltalk_10114_3": 23,
 "smalltalk_10114_4": 25,
 "smalltalk_10114_5": 29,
 "smalltalk_10115_1": 33,
 "smalltalk_10115_2": 54,
 "smalltalk_10115_3": 67,
 "smalltalk_10115_4": 22,
 "smalltalk_10115_5": 43,
 "smalltalk_10116_1": 35,
 "smalltalk_10116_2": 29,
 "smalltalk_10116_3": 36,
 "smalltalk_10116_4": 31,
 "smalltalk_10116_5": 28,
 "smalltalk_10117_1": 31,
 "smalltalk_10117_2": 30,
 "smalltalk_10117_3": 29,
 "smalltalk_10117_4": 36,
 "smalltalk_10117_5": 29,
 "smalltalk_10203_4": 20,
 "smalltalk_10203_5": 19,
 "smalltalk_10205_1": 22,
 "smalltalk_10205_4": 20,
 "smalltalk_10206_1": 27,
 "smalltalk_10206_3": 20,
 "smalltalk_10207_2": 20,
 "smalltalk_10207_5": 19,
 "smalltalk_10208_1": 27,
 "smalltalk_10208_2": 20,
 "smalltalk_10208_3": 24,
 "smalltalk_10208_4": 19,
 "smalltalk_10208_5": 19,
 "smalltalk_10209_2": 20,
 "smalltalk_10209_3": 20,
 "smalltalk_10209_4": 21,
 "smalltalk_10209_5": 23,
 "smalltalk_10210_1": 21,
 "smalltalk_10210_2": 24,
 "smalltalk_10210_3": 26,
 "smalltalk_10210_4": 24,
 "smalltalk_10210_5": 21,
 "smalltalk_10211_2": 21,
 "smalltalk_10211_3": 24,
 "smalltalk_10211_4": 20,
 "smalltalk_10211_5": 23,
 "smalltalk_10212_1": 20,
 "smalltalk_10212_2": 24,
 "smalltalk_10212_3": 27,
 "smalltalk_10212_5": 23,
 "smalltalk_10213_1": 29,
 "smalltalk_10213_2": 27,
 "smalltalk_10213_3": 28,
 "smalltalk_10213_4": 31,
 "smalltalk_10213_5": 22,
 "smalltalk_10214_1": 28,
 "smalltalk_10214_2": 30,
 "smalltalk_10214_3": 26,
 "smalltalk_10214_4": 28,
 "smalltalk_10214_5": 27,
 "smalltalk_10215_1": 28,
 "smalltalk_10215_2": 32,
 "smalltalk_10215_3": 37,
 "smalltalk_10215_4": 24,
 "smalltalk_10215_5": 27,
 "smalltalk_10216_1": 28,
 "smalltalk_10216_2": 23,
 "smalltalk_10216_3": 34,
 "smalltalk_10216_4": 24,
 "smalltalk_10216_5": 28,
 "smalltalk_10302_5": 19,
 "smalltalk_10303_4": 20,
 "smalltalk_10305_4": 19,
 "smalltalk_10305_5": 23,
 "smalltalk_10306_5": 25,
 "smalltalk_10307_3": 19,
 "smalltalk_10307_4": 20,
 "smalltalk_10307_5": 23,
 "smalltalk_10308_2": 20,
 "smalltalk_10308_3": 19,
 "smalltalk_10308_5": 20,
 "smalltalk_10309_1": 23,
 "smalltalk_10309_2": 22,
 "smalltalk_10309_3": 23,
 "smalltalk_10310_1": 27,
 "smalltalk_10310_2": 30,
 "smalltalk_10310_3": 29,
 "smalltalk_10310_4": 33,
 "smalltalk_10310_5": 32,
 "smalltalk_10311_1": 34,
 "smalltalk_10311_2": 24,
 "smalltalk_10311_3": 26,
 "smalltalk_10311_5": 20,
 "smalltalk_10312_1": 28,
 "smalltalk_10312_2": 34,
 "smalltalk_10312_3": 22,
 "smalltalk_10312_4": 23,
 "smalltalk_10312_5": 19,
 "smalltalk_10313_1": 37,
 "smalltalk_10313_2": 37,
 "smalltalk_10313_3": 48,
 "smalltalk_10314_1": 31,
 "smalltalk_10314_2": 23,
 "smalltalk_10314_3": 31,
 "smalltalk_10314_4": 28,
 "smalltalk_10314_5": 34,
 "smalltalk_10315_1": 28,
 "smalltalk_10315_2": 27,
 "smalltalk_10315_3": 22,
 "smalltalk_10315_4": 34,
 "smalltalk_10315_5": 26,
 "smalltalk_10316_1": 34,
 "smalltalk_10316_2": 31,
 "smalltalk_10316_3": 36,
 "smalltalk_10316_4": 19,
 "smalltalk_10316_5": 20,
 "smalltalk_10405_1": 19,
 "smalltalk_10405_2": 21,
 "smalltalk_10405_4": 27,
 "smalltalk_10405_5": 33,
 "smalltalk_10406_1": 21,
 "smalltalk_10406_5": 23,
 "smalltalk_10407_1": 25,
 "smalltalk_10407_2": 26,
 "smalltalk_10407_3": 25,
 "smalltalk_10407_4": 24,
 "smalltalk_10407_5": 26,
 "smalltalk_10408_1": 22,
 "smalltalk_10408_2": 24,
 "smalltalk_10408_3": 26,
 "smalltalk_10408_4": 26,
 "smalltalk_10408_5": 26,
 "smalltalk_10409_2": 25,
 "smalltalk_10409_4": 25,
 "smalltalk_10409_5": 22,
 "smalltalk_10410_4": 23,
 "smalltalk_10410_5": 22,
 "smalltalk_10411_3": 21,
 "smalltalk_10411_4": 24,
 "smalltalk_10411_5": 21,
 "smalltalk_10412_1": 22,
 "smalltalk_10412_2": 33,
 "smalltalk_10412_3": 31,
 "smalltalk_10412_4": 34,
 "smalltalk_10412_5": 23,
 "smalltalk_10413_1": 27,
 "smalltalk_10413_2": 20,
 "smalltalk_10413_3": 20,
 "smalltalk_10413_4": 32,
 "smalltalk_10413_5": 23,
 "smalltalk_10414_1": 33,
 "smalltalk_10414_2": 27,
 "smalltalk_10414_3": 23,
 "smalltalk_10414_4": 32,
 "smalltalk_10414_5": 30,
 "smalltalk_10415_1": 35,
 "smalltalk_10415_2": 37,
 "smalltalk_10415_3": 30,
 "smalltalk_10415_4": 30,
 "smalltalk_10415_5": 40,
 "smalltalk_10416_1": 31,
 "smalltalk_10416_2": 26,
 "smalltalk_10416_3": 26,
 "smalltalk_10416_4": 29,
 "smalltalk_10416_5": 32,
 "smalltalk_10503_5": 19,
 "smalltalk_10504_2": 19,
 "smalltalk_10504_4": 24,
 "smalltalk_10504_5": 21,
 "smalltalk_10505_4": 19,
 "smalltalk_10506_1": 23,
 "smalltalk_10506_3": 21,
 "smalltalk_10506_4": 20,
 "smalltalk_10506_5": 22,
 "smalltalk_10507_3": 24,
 "smalltalk_10507_4": 19,
 "smalltalk_10508_1": 19,
 "smalltalk_10508_2": 19,
 "smalltalk_10508_3": 24,
 "smalltalk_10508_5": 20,
 "smalltalk_10509_1": 27,
 "smalltalk_10509_2": 25,
 "smalltalk_10509_4": 24,
 "smalltalk_10509_5": 24,
 "smalltalk_10510_2": 22,
 "smalltalk_10510_3": 21,
 "smalltalk_10510_4": 25,
 "smalltalk_10510_5": 25,
 "smalltalk_10511_1": 23,
 "smalltalk_10511_3": 24,
 "smalltalk_10511_4": 19,
 "smalltalk_10511_5": 22,
 "smalltalk_10512_1": 27,
 "smalltalk_10512_2": 33,
 "smalltalk_10512_3": 29,
 "smalltalk_10512_5": 21,
 "smalltalk_10513_2": 22,
 "smalltalk_10513_3": 23,
 "smalltalk_10513_5": 20,
 "smalltalk_10514_1": 26,
 "smalltalk_10514_2": 31,
 "smalltalk_10514_3": 27,
 "smalltalk_10514_4": 36,
 "smalltalk_10514_5": 25,
 "smalltalk_10515_1": 23,
 "smalltalk_10515_2": 32,
 "smalltalk_10515_3": 26,
 "smalltalk_10515_4": 31,
 "smalltalk_10515_5": 32,
 "smalltalk_10604_2": 22,
 "smalltalk_10604_4": 19,
 "smalltalk_10605_2": 19,
 "smalltalk_10605_4": 24,
 "smalltalk_10606_4": 19,
 "smalltalk_10606_5": 25,
 "smalltalk_10607_2": 21,
 "smalltalk_10607_5": 24,
 "smalltalk_10608_1": 21,
 "smalltalk_10609_2": 22,
 "smalltalk_10609_4": 22,
 "smalltalk_10609_5": 22,
 "smalltalk_10610_1": 23,
 "smalltalk_10610_3": 23,
 "smalltalk_10610_4": 24,
 "smalltalk_10610_5": 24,
 "smalltalk_10611_1": 23,
 "smalltalk_10611_2": 21,
 "smalltalk_10611_3": 22,
 "smalltalk_10611_4": 22,
 "smalltalk_10612_1": 27,
 "smalltalk_10612_2": 26,
 "smalltalk_10612_3": 30,
 "smalltalk_10612_4": 25,
 "smalltalk_10612_5": 23,
 "smalltalk_10613_1": 32,
 "smalltalk_10613_2": 44,
 "smalltalk_10613_3": 35,
 "smalltalk_10613_4": 37,
 "smalltalk_10613_5": 34,
 "smalltalk_10614_1": 24,
 "smalltalk_10614_2": 33,
 "smalltalk_10614_3": 30,
 "smalltalk_10614_4": 28,
 "smalltalk_10614_5": 32,
 "smalltalk_10615_1": 29,
 "smalltalk_10615_2": 29,
 "smalltalk_10615_3": 28,
 "smalltalk_10615_4": 30,
 "smalltalk_10615_5": 33,
 "smalltalk_10616_1": 25,
 "smalltalk_10616_2": 32,
 "smalltalk_10616_3": 27,
 "smalltalk_10616_4": 32,
 "smalltalk_10616_5": 27,
 "smalltalk_10617_1": 20,
 "smalltalk_10617_2": 27,
 "smalltalk_10617_3": 31,
 "smalltalk_10617_4": 28,
 "smalltalk_10701_2": 19,
 "smalltalk_10705_3": 19,
 "smalltalk_10705_4": 19,
 "smalltalk_10705_5": 20,
 "smalltalk_10706_1": 20,
 "smalltalk_10706_2": 22,
 "smalltalk_10706_3": 22,
 "smalltalk_10706_4": 23,
 "smalltalk_10706_5": 19,
 "smalltalk_10707_5": 22,
 "smalltalk_10708_1": 20,
 "smalltalk_10708_2": 23,
 "smalltalk_10708_5": 21,
 "smalltalk_10709_2": 22,
 "smalltalk_10709_4": 26,
 "smalltalk_10709_5": 28,
 "smalltalk_10710_1": 27,
 "smalltalk_10710_1_A": 24,
 "smalltalk_10710_2": 24,
 "smalltalk_10710_2_A": 24,
 "smalltalk_10710_3": 21,
 "smalltalk_10710_4": 28,
 "smalltalk_10710_5": 25,
 "smalltalk_10710_5_A": 26,
 "smalltalk_10711_1": 20,
 "smalltalk_10711_3": 27,
 "smalltalk_10712_1": 20,
 "smalltalk_10712_2": 24,
 "smalltalk_10712_3": 22,
 "smalltalk_10712_4": 22,
 "smalltalk_10712_5": 27,
 "smalltalk_10713_1": 21,
 "smalltalk_10713_2": 26,
 "smalltalk_10713_3": 22,
 "smalltalk_10713_4": 32,
 "smalltalk_10713_5": 37,
 "smalltalk_10714_1": 31,
 "smalltalk_10714_2": 23,
 "smalltalk_10714_3": 36,
 "smalltalk_10714_4": 26,
 "smalltalk_10714_5": 28,
 "smalltalk_10715_1": 27,
 "smalltalk_10715_2": 27,
 "smalltalk_10715_3": 44,
 "smalltalk_10715_4": 38,
 "smalltalk_10715_5": 48,
 "smalltalk_10716_1": 25,
 "smalltalk_10716_2": 35,
 "smalltalk_10716_3": 30,
 "smalltalk_10716_4": 36,
 "smalltalk_10716_5": 28,
 "smalltalk_10717_1": 38,
 "smalltalk_10717_2": 19,
 "smalltalk_10717_4": 20,
 "smalltalk_10801_5": 23,
 "smalltalk_10802_1": 22,
 "smalltalk_10802_4": 20,
 "smalltalk_10802_5": 22,
 "smalltalk_10804_4": 20,
 "smalltalk_10805_5": 20,
 "smalltalk_10806_3": 22,
 "smalltalk_10806_5": 19,
 "smalltalk_10807_3": 23,
 "smalltalk_10807_4": 33,
 "smalltalk_10808_3": 25,
 "smalltalk_10808_5": 21,
 "smalltalk_10809_1": 25,
 "smalltalk_10809_2": 20,
 "smalltalk_10809_3": 28,
 "smalltalk_10809_5": 21,
 "smalltalk_10810_1": 21,
 "smalltalk_10810_3": 21,
 "smalltalk_10810_4": 23,
 "smalltalk_10810_5": 27,
 "smalltalk_10811_1": 29,
 "smalltalk_10811_2": 28,
 "smalltalk_10811_3": 26,
 "smalltalk_10811_4": 24,
 "smalltalk_10811_5": 26,
 "smalltalk_10812_1": 25,
 "smalltalk_10812_2": 22,
 "smalltalk_10812_3": 34,
 "smalltalk_10812_4": 24,
 "smalltalk_10812_5": 31,
 "smalltalk_10813_2": 29,
 "smalltalk_10813_3": 30,
 "smalltalk_10813_4": 23,
 "smalltalk_10813_5": 25,
 "smalltalk_10814_1": 28,
 "smalltalk_10814_2": 29,
 "smalltalk_10814_3": 30,
 "smalltalk_10814_4": 34,
 "smalltalk_10814_5": 27,
 "smalltalk_10815_1": 31,
 "smalltalk_10815_2": 32,
 "smalltalk_10815_3": 24,
 "smalltalk_10815_4": 30,
 "smalltalk_10815_5": 28,
 "smalltalk_10816_1": 29,
 "smalltalk_10816_2": 28,
 "smalltalk_10816_3": 22,
 "smalltalk_10816_4": 36,
 "smalltalk_10816_5": 31,
 "smalltalk_10901_4": 24,
 "smalltalk_10901_5": 21,
 "smalltalk_10902_2": 22,
 "smalltalk_10903_5": 19,
 "smalltalk_10904_2": 22,
 "smalltalk_10904_3": 19,
 "smalltalk_10904_4": 25,
 "smalltalk_10904_5": 29,
 "smalltalk_10905_1": 19,
 "smalltalk_10907_2": 20,
 "smalltalk_10907_5": 20,
 "smalltalk_10908_2": 20,
 "smalltalk_10908_5": 22,
 "smalltalk_10909_2": 22,
 "smalltalk_10909_3": 27,
 "smalltalk_10909_4": 27,
 "smalltalk_10909_5": 23,
 "smalltalk_10910_1": 19,
 "smalltalk_10910_2": 22,
 "smalltalk_10910_3": 25,
 "smalltalk_10911_1": 23,
 "smalltalk_10911_2": 28,
 "smalltalk_10911_3": 29,
 "smalltalk_10911_4": 27,
 "smalltalk_10911_5": 27,
 "smalltalk_10912_1": 21,
 "smalltalk_10912_2": 24,
 "smalltalk_10912_3": 20,
 "smalltalk_10912_4": 24,
 "smalltalk_10912_5": 26,
 "smalltalk_10913_1": 21,
 "smalltalk_10913_2": 34,
 "smalltalk_10913_3": 31,
 "smalltalk_10913_4": 31,
 "smalltalk_10913_5": 28,
 "smalltalk_10914_2": 24,
 "smalltalk_10914_3": 21,
 "smalltalk_10914_4": 21,
 "smalltalk_10914_5": 25,
 "smalltalk_10915_1": 30,
 "smalltalk_10915_2": 31,
 "smalltalk_10915_3": 30,
 "smalltalk_10915_4": 25,
 "smalltalk_10915_5": 26,
 "smalltalk_10916_1": 31,
 "smalltalk_10916_2": 26,
 "smalltalk_10916_3": 30,
 "smalltalk_10916_4": 23,
 "smalltalk_10916_5": 31,
 "smalltalk_10917_1": 29,
 "smalltalk_10917_2": 28,
 "smalltalk_10917_3": 24,
 "smalltalk_10917_4": 32,
 "smalltalk_10917_5": 25,
 "smalltalk_11001_1": 19,
 "smalltalk_11001_5": 21,
 "smalltalk_11002_5": 20,
 "smalltalk_11005_4": 19,
 "smalltalk_11007_2": 20,
 "smalltalk_11007_3": 20,
 "smalltalk_11008_2": 25,
 "smalltalk_11008_4": 22,
 "smalltalk_11008_5": 20,
 "smalltalk_11009_2": 20,
 "smalltalk_11009_3": 22,
 "smalltalk_11009_5": 26,
 "smalltalk_11010_1": 24,
 "smalltalk_11010_2": 25,
 "smalltalk_11010_3": 22,
 "smalltalk_11010_4": 25,
 "smalltalk_11010_5": 20,
 "smalltalk_11011_3": 21,
 "smalltalk_11011_4": 22,
 "smalltalk_11011_5": 21,
 "smalltalk_11012_1": 25,
 "smalltalk_11012_3": 25,
 "smalltalk_11012_4": 26,
 "smalltalk_11012_5": 19,
 "smalltalk_11013_1": 22,
 "smalltalk_11013_2": 25,
 "smalltalk_11013_3": 24,
 "smalltalk_11013_4": 20,
 "smalltalk_11013_5": 21,
 "smalltalk_11014_1": 21,
 "smalltalk_11014_2": 31,
 "smalltalk_11014_3": 26,
 "smalltalk_11014_4": 24,
 "smalltalk_11014_5": 23,
 "smalltalk_11015_1": 32,
 "smalltalk_11015_2": 23,
 "smalltalk_11015_3": 25,
 "smalltalk_11015_4": 30,
 "smalltalk_11015_5": 39,
 "smalltalk_11016_1": 25,
 "smalltalk_11016_2": 25,
 "smalltalk_11016_3": 30,
 "smalltalk_11016_4": 25,
 "smalltalk_11016_5": 35,
 "smalltalk_11017_1": 34,
 "smalltalk_11017_2": 31,
 "smalltalk_11017_3": 36,
 "smalltalk_11017_4": 19,
 "smalltalk_11017_5": 20,
 "smalltalk_11104_5": 25,
 "smalltalk_11105_2": 20,
 "smalltalk_11105_3": 19,
 "smalltalk_11105_5": 20,
 "smalltalk_11106_4": 19,
 "smalltalk_11107_1": 22,
 "smalltalk_11107_3": 22,
 "smalltalk_11107_4": 31,
 "smalltalk_11107_5": 23,
 "smalltalk_11108_2": 20,
 "smalltalk_11108_4": 24,
 "smalltalk_11108_5": 23,
 "smalltalk_11109_1": 24,
 "smalltalk_11109_5": 25,
 "smalltalk_11110_2": 21,
 "smalltalk_11110_3": 19,
 "smalltalk_11110_4": 21,
 "smalltalk_11110_5": 23,
 "smalltalk_11111_1": 23,
 "smalltalk_11111_2": 21,
 "smalltalk_11111_4": 21,
 "smalltalk_11111_5": 27,
 "smalltalk_11112_1": 21,
 "smalltalk_11112_2": 20,
 "smalltalk_11112_3": 34,
 "smalltalk_11112_4": 25,
 "smalltalk_11112_5": 20,
 "smalltalk_11113_1": 21,
 "smalltalk_11113_2": 24,
 "smalltalk_11113_3": 25,
 "smalltalk_11113_4": 21,
 "smalltalk_11113_5": 26,
 "smalltalk_11114_1": 30,
 "smalltalk_11114_2": 28,
 "smalltalk_11114_3": 29,
 "smalltalk_11114_4": 23,
 "smalltalk_11114_5": 24,
 "smalltalk_11115_1": 23,
 "smalltalk_11115_2": 34,
 "smalltalk_11115_3": 27,
 "smalltalk_11115_4": 33,
 "smalltalk_11115_5": 29,
 "smalltalk_11116_1": 27,
 "smalltalk_11116_2": 30,
 "smalltalk_11116_3": 28,
 "smalltalk_11116_4": 28,
 "smalltalk_11116_5": 34,
 "smalltalk_11201_4": 28,
 "smalltalk_11201_5": 23,
 "smalltalk_11202_4": 20,
 "smalltalk_11205_3": 27,
 "smalltalk_11207_1": 20,
 "smalltalk_11207_3": 19,
 "smalltalk_11207_4": 22,
 "smalltalk_11207_5": 19,
 "smalltalk_11208_1": 19,
 "smalltalk_11208_5": 21,
 "smalltalk_11209_1": 23,
 "smalltalk_11209_2": 26,
 "smalltalk_11209_3": 22,
 "smalltalk_11209_5": 24,
 "smalltalk_11210_1": 22,
 "smalltalk_11210_2": 27,
 "smalltalk_11210_3": 23,
 "smalltalk_11210_4": 34,
 "smalltalk_11210_5": 20,
 "smalltalk_11211_1": 24,
 "smalltalk_11211_2": 31,
 "smalltalk_11211_3": 36,
 "smalltalk_11211_4": 32,
 "smalltalk_11211_5": 25,
 "smalltalk_11212_1": 27,
 "smalltalk_11212_2": 21,
 "smalltalk_11212_3": 27,
 "smalltalk_11212_4": 36,
 "smalltalk_11212_5": 29,
 "smalltalk_11213_1": 38,
 "smalltalk_11213_2": 30,
 "smalltalk_11213_3": 40,
 "smalltalk_11213_4": 25,
 "smalltalk_11213_5": 29,
 "smalltalk_11214_1": 29,
 "smalltalk_11214_2": 24,
 "smalltalk_11214_3": 22,
 "smalltalk_11214_4": 25,
 "smalltalk_11214_5": 23,
 "smalltalk_11215_1": 22,
 "smalltalk_11215_2": 23,
 "smalltalk_11215_3": 32,
 "smalltalk_11215_4": 26,
 "smalltalk_11215_5": 27,
 "smalltalk_11216_1": 23,
 "smalltalk_11216_2": 26,
 "smalltalk_11216_3": 42,
 "smalltalk_11217_1": 29,
 "smalltalk_11217_2": 35,
 "smalltalk_11217_3": 42,
 "smalltalk_11217_4": 44,
 "smalltalk_11217_5": 44
}
INDEX['banks'].update({
 "battle_allydead_10101_1": "Voice_Default_0.bank",
 "battle_allydead_10102_1": "Voice_Default_0.bank",
 "battle_allydead_10103_1": "Voice_Default_0.bank",
 "battle_allydead_10201_1": "Voice_Default_0.bank",
 "battle_allydead_10202_1": "Voice_Default_0.bank",
 "battle_allydead_10203_1": "Voice_Default_0.bank",
 "battle_allydead_10301_1": "Voice_Default_0.bank",
 "battle_allydead_10302_1": "Voice_Default_0.bank",
 "battle_allydead_10303_1": "Voice_Default_0.bank",
 "battle_allydead_10401_1": "Voice_Default_0.bank",
 "battle_allydead_10402_1": "Voice_Default_0.bank",
 "battle_allydead_10403_1": "Voice_Default_0.bank",
 "battle_allydead_10501_1": "Voice_Default_0.bank",
 "battle_allydead_10502_1": "Voice_Default_0.bank",
 "battle_allydead_10503_1": "Voice_Default_0.bank",
 "battle_allydead_10601_1": "Voice_Default_0.bank",
 "battle_allydead_10602_1": "Voice_Default_0.bank",
 "battle_allydead_10603_1": "Voice_Default_0.bank",
 "battle_allydead_10701_1": "Voice_Default_0.bank",
 "battle_allydead_10702_1": "Voice_Default_0.bank",
 "battle_allydead_10703_1": "Voice_Default_0.bank",
 "battle_allydead_10801_1": "Voice_Default_0.bank",
 "battle_allydead_10802_1": "Voice_Default_0.bank",
 "battle_allydead_10803_1": "Voice_Default_0.bank",
 "battle_allydead_10804_1": "Voice_Default_0.bank",
 "battle_allydead_10901_1": "Voice_Default_0.bank",
 "battle_allydead_10902_1": "Voice_Default_0.bank",
 "battle_allydead_10903_1": "Voice_Default_0.bank",
 "battle_allydead_11001_1": "Voice_Default_0.bank",
 "battle_allydead_11002_1": "Voice_Default_0.bank",
 "battle_allydead_11003_1": "Voice_Default_0.bank",
 "battle_allydead_11004_1": "Voice_Default_0.bank",
 "battle_allydead_11101_1": "Voice_Default_0.bank",
 "battle_allydead_11102_1": "Voice_Default_0.bank",
 "battle_allydead_11103_1": "Voice_Default_0.bank",
 "battle_allydead_11201_1": "Voice_Default_0.bank",
 "battle_allydead_11202_1": "Voice_Default_0.bank",
 "battle_allydead_11203_1": "Voice_Default_0.bank",
 "battle_break_10101_1": "Voice_Default_0.bank",
 "battle_break_10102_1": "Voice_Default_0.bank",
 "battle_break_10103_1": "Voice_Default_0.bank",
 "battle_break_10104_1": "Voice_Default_S2_3.bank",
 "battle_break_10105_1": "Voice_Default_S2_4.bank",
 "battle_break_10106_1": "Voice_Default_S2_4.bank",
 "battle_break_10107_1": "Voice_Default_S3_3.bank",
 "battle_break_10108_1": "Voice_Default_S3_4.bank",
 "battle_break_10109_1": "Voice_Default_S4_3.bank",
 "battle_break_10110_1": "Voice_Default_S4_4.bank",
 "battle_break_10111_1": "Voice_Default_S5_4.bank",
 "battle_break_10112_1": "Voice_Default_S5_4.bank",
 "battle_break_10113_1": "Voice_Default_S6_3.bank",
 "battle_break_10114_1": "Voice_Default_S6_4.bank",
 "battle_break_10115_1": "Voice_Default_S7_3.bank",
 "battle_break_10116_1": "Voice_Default_S7_4.bank",
 "battle_break_10117_1": "Voice_Default_S8_3.bank",
 "battle_break_10201_1": "Voice_Default_0.bank",
 "battle_break_10202_1": "Voice_Default_0.bank",
 "battle_break_10203_1": "Voice_Default_0.bank",
 "battle_break_10204_1": "Voice_Default_0.bank",
 "battle_break_10205_1": "Voice_Default_S2_4.bank",
 "battle_break_10206_1": "Voice_Default_S2_4.bank",
 "battle_break_10207_1": "Voice_Default_S2_4.bank",
 "battle_break_10208_1": "Voice_Default_S3_4.bank",
 "battle_break_10209_1": "Voice_Default_S4_2.bank",
 "battle_break_10210_1": "Voice_Default_S4_4.bank",
 "battle_break_10211_1": "Voice_Default_S5_4.bank",
 "battle_break_10212_1": "Voice_Default_S6_2.bank",
 "battle_break_10213_1": "Voice_Default_S6_4.bank",
 "battle_break_10214_1": "Voice_Default_S7_1.bank",
 "battle_break_10216_1": "Voice_Default_S7_4.bank",
 "battle_break_10301_1": "Voice_Default_0.bank",
 "battle_break_10302_1": "Voice_Default_0.bank",
 "battle_break_10303_1": "Voice_Default_0.bank",
 "battle_break_10304_1": "Voice_Default_0.bank",
 "battle_break_10305_1": "Voice_Default_S2_4.bank",
 "battle_break_10306_1": "Voice_Default_S3_2.bank",
 "battle_break_10307_1": "Voice_Default_S3_4.bank",
 "battle_break_10308_1": "Voice_Default_S3_4.bank",
 "battle_break_10309_1": "Voice_Default_S4_4.bank",
 "battle_break_10310_1": "Voice_Default_S5_3.bank",
 "battle_break_10311_1": "Voice_Default_S5_4.bank",
 "battle_break_10312_1": "Voice_Default_S6_3.bank",
 "battle_break_10313_1": "Voice_Default_S6_4.bank",
 "battle_break_10315_1": "Voice_Default_S8_3.bank",
 "battle_break_10316_1": "Voice_Default_S8_3.bank",
 "battle_break_10402_1": "Voice_Default_0.bank",
 "battle_break_10403_1": "Voice_Default_0.bank",
 "battle_break_10404_1": "Voice_Default_0.bank",
 "battle_break_10405_1": "Voice_Default_S2_4.bank",
 "battle_break_10406_1": "Voice_Default_S3_1.bank",
 "battle_break_10407_1": "Voice_Default_S3_4.bank",
 "battle_break_10408_1": "Voice_Default_S4_3.bank",
 "battle_break_10409_1": "Voice_Default_S4_4.bank",
 "battle_break_10410_1": "Voice_Default_S4_4.bank",
 "battle_break_10410_2": "Voice_Default_S4_4.bank",
 "battle_break_10411_1": "Voice_Default_S5_4.bank",
 "battle_break_10412_1": "Voice_Default_S6_4.bank",
 "battle_break_10413_1": "Voice_Default_S6_4.bank",
 "battle_break_10414_1": "Voice_Default_S7_3.bank",
 "battle_break_10415_1": "Voice_Default_S7_4.bank",
 "battle_break_10416_1": "Voice_Default_S8_1.bank",
 "battle_break_10501_1": "Voice_Default_0.bank",
 "battle_break_10502_1": "Voice_Default_0.bank",
 "battle_break_10503_1": "Voice_Default_0.bank",
 "battle_break_10504_1": "Voice_Default_0.bank",
 "battle_break_10505_1": "Voice_Default_S2_1.bank",
 "battle_break_10506_1": "Voice_Default_S2_4.bank",
 "battle_break_10507_1": "Voice_Default_S3_2.bank",
 "battle_break_10508_1": "Voice_Default_S3_4.bank",
 "battle_break_10509_1": "Voice_Default_S4_1.bank",
 "battle_break_10510_1": "Voice_Default_S4_4.bank",
 "battle_break_10511_1": "Voice_Default_S5_1.bank",
 "battle_break_10512_1": "Voice_Default_S6_3.bank",
 "battle_break_10513_1": "Voice_Default_S6_4.bank",
 "battle_break_10514_1": "Voice_Default_S7_3.bank",
 "battle_break_10515_1": "Voice_Default_S7_4.bank",
 "battle_break_10601_1": "Voice_Default_0.bank",
 "battle_break_10602_1": "Voice_Default_0.bank",
 "battle_break_10603_1": "Voice_Default_0.bank",
 "battle_break_10604_1": "Voice_Default_0.bank",
 "battle_break_10605_1": "Voice_Default_S2_4.bank",
 "battle_break_10606_1": "Voice_Default_S2_4.bank",
 "battle_break_10607_1": "Voice_Default_S2_4.bank",
 "battle_break_10608_1": "Voice_Default_S3_4.bank",
 "battle_break_10609_1": "Voice_Default_S4_4.bank",
 "battle_break_10610_1": "Voice_Default_S5_2.bank",
 "battle_break_10611_1": "Voice_Default_S5_4.bank",
 "battle_break_10612_1": "Voice_Default_S5_4.bank",
 "battle_break_10613_1": "Voice_Default_S6_4.bank",
 "battle_break_10614_1": "Voice_Default_S7_3.bank",
 "battle_break_10615_1": "Voice_Default_S7_4.bank",
 "battle_break_10616_1": "Voice_Default_S7_4.bank",
 "battle_break_10617_1": "Voice_Default_S8_3.bank",
 "battle_break_10702_1": "Voice_Default_0.bank",
 "battle_break_10703_1": "Voice_Default_0.bank",
 "battle_break_10704_1": "Voice_Default_0.bank",
 "battle_break_10705_1": "Voice_Default_S2_2.bank",
 "battle_break_10706_1": "Voice_Default_S2_4.bank",
 "battle_break_10707_1": "Voice_Default_S3_3.bank",
 "battle_break_10708_1": "Voice_Default_S3_4.bank",
 "battle_break_10709_1": "Voice_Default_S4_4.bank",
 "battle_break_10711_1": "Voice_Default_S5_4.bank",
 "battle_break_10712_1": "Voice_Default_S5_4.bank",
 "battle_break_10713_1": "Voice_Default_S6_4.bank",
 "battle_break_10714_1": "Voice_Default_S6_4.bank",
 "battle_break_10715_1": "Voice_Default_S7_4.bank",
 "battle_break_10716_1": "Voice_Default_S7_4.bank",
 "battle_break_10717_1": "Voice_Default_S8_3.bank",
 "battle_break_10801_1": "Voice_Default_0.bank",
 "battle_break_10802_1": "Voice_Default_0.bank",
 "battle_break_10803_1": "Voice_Default_0.bank",
 "battle_break_10804_1": "Voice_Default_0.bank",
 "battle_break_10805_1": "Voice_Default_S2_3.bank",
 "battle_break_10806_1": "Voice_Default_S2_4.bank",
 "battle_break_10807_1": "Voice_Default_S2_4.bank",
 "battle_break_10808_1": "Voice_Default_S3_4.bank",
 "battle_break_10809_1": "Voice_Default_S4_3.bank",
 "battle_break_10810_1": "Voice_Default_S4_4.bank",
 "battle_break_10811_1": "Voice_Default_S5_4.bank",
 "battle_break_10812_1": "Voice_Default_S6_3.bank",
 "battle_break_10813_1": "Voice_Default_S6_4.bank",
 "battle_break_10814_1": "Voice_Default_S7_3.bank",
 "battle_break_10815_1": "Voice_Default_S7_4.bank",
 "battle_break_10816_1": "Voice_Default_S8_1.bank",
 "battle_break_10901_1": "Voice_Default_0.bank",
 "battle_break_10902_1": "Voice_Default_0.bank",
 "battle_break_10903_1": "Voice_Default_0.bank",
 "battle_break_10904_1": "Voice_Default_0.bank",
 "battle_break_10905_1": "Voice_Default_S2_1.bank",
 "battle_break_10906_1": "Voice_Default_S2_4.bank",
 "battle_break_10907_1": "Voice_Default_S2_4.bank",
 "battle_break_10908_1": "Voice_Default_S3_4.bank",
 "battle_break_10909_1": "Voice_Default_S4_4.bank",
 "battle_break_10910_1": "Voice_Default_S4_4.bank",
 "battle_break_10911_1": "Voice_Default_S5_3.bank",
 "battle_break_10912_1": "Voice_Default_S6_1.bank",
 "battle_break_10913_1": "Voice_Default_S6_3.bank",
 "battle_break_10914_1": "Voice_Default_S6_4.bank",
 "battle_break_10916_1": "Voice_Default_S7_4.bank",
 "battle_break_10917_1": "Voice_Default_S8_2.bank",
 "battle_break_11001_1": "Voice_Default_0.bank",
 "battle_break_11002_1": "Voice_Default_0.bank",
 "battle_break_11003_1": "Voice_Default_0.bank",
 "battle_break_11004_1": "Voice_Default_0.bank",
 "battle_break_11005_1": "Voice_Default_0.bank",
 "battle_break_11006_1": "Voice_Default_S2_4.bank",
 "battle_break_11007_1": "Voice_Default_S2_4.bank",
 "battle_break_11008_1": "Voice_Default_S3_3.bank",
 "battle_break_11010_1": "Voice_Default_S5_1.bank",
 "battle_break_11011_1": "Voice_Default_S5_3.bank",
 "battle_break_11012_1": "Voice_Default_S5_4.bank",
 "battle_break_11013_1": "Voice_Default_S6_3.bank",
 "battle_break_11014_1": "Voice_Default_S6_4.bank",
 "battle_break_11015_1": "Voice_Default_S7_3.bank",
 "battle_break_11017_1": "Voice_Default_S8_3.bank",
 "battle_break_11101_1": "Voice_Default_0.bank",
 "battle_break_11102_1": "Voice_Default_0.bank",
 "battle_break_11103_1": "Voice_Default_0.bank",
 "battle_break_11104_1": "Voice_Default_0.bank",
 "battle_break_11105_1": "Voice_Default_S2_4.bank",
 "battle_break_11106_1": "Voice_Default_S3_3.bank",
 "battle_break_11107_1": "Voice_Default_S3_4.bank",
 "battle_break_11108_1": "Voice_Default_S4_1.bank",
 "battle_break_11109_1": "Voice_Default_S4_3.bank",
 "battle_break_11110_1": "Voice_Default_S4_4.bank",
 "battle_break_11111_1": "Voice_Default_S5_2.bank",
 "battle_break_11112_1": "Voice_Default_S5_4.bank",
 "battle_break_11113_1": "Voice_Default_S6_4.bank",
 "battle_break_11114_1": "Voice_Default_S7_1.bank",
 "battle_break_11115_1": "Voice_Default_S7_4.bank",
 "battle_break_11116_1": "Voice_Default_S8_3.bank",
 "battle_break_11201_1": "Voice_Default_0.bank",
 "battle_break_11202_1": "Voice_Default_0.bank",
 "battle_break_11203_1": "Voice_Default_0.bank",
 "battle_break_11204_1": "Voice_Default_0.bank",
 "battle_break_11205_1": "Voice_Default_S2_2.bank",
 "battle_break_11206_1": "Voice_Default_S2_4.bank",
 "battle_break_11207_1": "Voice_Default_S3_1.bank",
 "battle_break_11208_1": "Voice_Default_S3_4.bank",
 "battle_break_11209_1": "Voice_Default_S4_2.bank",
 "battle_break_11210_1": "Voice_Default_S5_3.bank",
 "battle_break_11211_1": "Voice_Default_S5_4.bank",
 "battle_break_11212_1": "Voice_Default_S6_1.bank",
 "battle_break_11213_1": "Voice_Default_S6_4.bank",
 "battle_break_11214_1": "Voice_Default_S7_3.bank",
 "battle_break_11215_1": "Voice_Default_S7_3.bank",
 "battle_break_11216_1": "Voice_Default_S7_4.bank",
 "battle_break_11217_1": "Voice_Default_S8_3.bank",
 "battle_break_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battle_clear_10101_1": "Voice_Default_0.bank",
 "battle_clear_10102_1": "Voice_Default_0.bank",
 "battle_clear_10103_1": "Voice_Default_0.bank",
 "battle_clear_10104_1": "Voice_Default_S2_3.bank",
 "battle_clear_10105_1": "Voice_Default_S2_4.bank",
 "battle_clear_10106_1": "Voice_Default_S2_4.bank",
 "battle_clear_10107_1": "Voice_Default_S3_3.bank",
 "battle_clear_10108_1": "Voice_Default_S3_4.bank",
 "battle_clear_10109_1": "Voice_Default_S4_3.bank",
 "battle_clear_10110_1": "Voice_Default_S4_4.bank",
 "battle_clear_10111_1": "Voice_Default_S5_4.bank",
 "battle_clear_10112_1": "Voice_Default_S5_4.bank",
 "battle_clear_10113_1": "Voice_Default_S6_3.bank",
 "battle_clear_10114_1": "Voice_Default_S6_4.bank",
 "battle_clear_10115_1": "Voice_Default_S7_3.bank",
 "battle_clear_10116_1": "Voice_Default_S7_4.bank",
 "battle_clear_10117_1": "Voice_Default_S8_3.bank",
 "battle_clear_10201_1": "Voice_Default_0.bank",
 "battle_clear_10202_1": "Voice_Default_0.bank",
 "battle_clear_10203_1": "Voice_Default_0.bank",
 "battle_clear_10204_1": "Voice_Default_0.bank",
 "battle_clear_10205_1": "Voice_Default_S2_4.bank",
 "battle_clear_10206_1": "Voice_Default_S2_4.bank",
 "battle_clear_10207_1": "Voice_Default_S2_4.bank",
 "battle_clear_10208_1": "Voice_Default_S3_4.bank",
 "battle_clear_10209_1": "Voice_Default_S4_2.bank",
 "battle_clear_10210_1": "Voice_Default_S4_4.bank",
 "battle_clear_10211_1": "Voice_Default_S5_4.bank",
 "battle_clear_10212_1": "Voice_Default_S6_2.bank",
 "battle_clear_10213_1": "Voice_Default_S6_4.bank",
 "battle_clear_10214_1": "Voice_Default_S7_1.bank",
 "battle_clear_10215_1": "Voice_Default_S7_3.bank",
 "battle_clear_10216_1": "Voice_Default_S7_4.bank",
 "battle_clear_10301_1": "Voice_Default_0.bank",
 "battle_clear_10302_1": "Voice_Default_0.bank",
 "battle_clear_10303_1": "Voice_Default_0.bank",
 "battle_clear_10304_1": "Voice_Default_0.bank",
 "battle_clear_10305_1": "Voice_Default_S2_4.bank",
 "battle_clear_10306_1": "Voice_Default_S3_2.bank",
 "battle_clear_10307_1": "Voice_Default_S3_4.bank",
 "battle_clear_10308_1": "Voice_Default_S3_4.bank",
 "battle_clear_10309_1": "Voice_Default_S4_4.bank",
 "battle_clear_10310_1": "Voice_Default_S5_3.bank",
 "battle_clear_10311_1": "Voice_Default_S5_4.bank",
 "battle_clear_10312_1": "Voice_Default_S6_3.bank",
 "battle_clear_10313_1": "Voice_Default_S6_4.bank",
 "battle_clear_10314_1": "Voice_Default_S7_2.bank",
 "battle_clear_10315_1": "Voice_Default_S8_3.bank",
 "battle_clear_10316_1": "Voice_Default_S8_3.bank",
 "battle_clear_10401_1": "Voice_Default_0.bank",
 "battle_clear_10402_1": "Voice_Default_0.bank",
 "battle_clear_10403_1": "Voice_Default_0.bank",
 "battle_clear_10404_1": "Voice_Default_0.bank",
 "battle_clear_10405_1": "Voice_Default_S2_4.bank",
 "battle_clear_10406_1": "Voice_Default_S3_1.bank",
 "battle_clear_10407_1": "Voice_Default_S3_4.bank",
 "battle_clear_10408_1": "Voice_Default_S4_3.bank",
 "battle_clear_10409_1": "Voice_Default_S4_4.bank",
 "battle_clear_10410_1": "Voice_Default_S4_4.bank",
 "battle_clear_10411_1": "Voice_Default_S5_4.bank",
 "battle_clear_10412_1": "Voice_Default_S6_4.bank",
 "battle_clear_10413_1": "Voice_Default_S6_4.bank",
 "battle_clear_10414_1": "Voice_Default_S7_3.bank",
 "battle_clear_10415_1": "Voice_Default_S7_4.bank",
 "battle_clear_10416_1": "Voice_Default_S8_1.bank",
 "battle_clear_10501_1": "Voice_Default_0.bank",
 "battle_clear_10502_1": "Voice_Default_0.bank",
 "battle_clear_10503_1": "Voice_Default_0.bank",
 "battle_clear_10504_1": "Voice_Default_0.bank",
 "battle_clear_10505_1": "Voice_Default_S2_1.bank",
 "battle_clear_10506_1": "Voice_Default_S2_4.bank",
 "battle_clear_10507_1": "Voice_Default_S3_2.bank",
 "battle_clear_10508_1": "Voice_Default_S3_4.bank",
 "battle_clear_10509_1": "Voice_Default_S4_1.bank",
 "battle_clear_10510_1": "Voice_Default_S4_4.bank",
 "battle_clear_10511_1": "Voice_Default_S5_1.bank",
 "battle_clear_10512_1": "Voice_Default_S6_3.bank",
 "battle_clear_10513_1": "Voice_Default_S6_4.bank",
 "battle_clear_10514_1": "Voice_Default_S7_3.bank",
 "battle_clear_10515_1": "Voice_Default_S7_4.bank",
 "battle_clear_10601_1": "Voice_Default_0.bank",
 "battle_clear_10602_1": "Voice_Default_0.bank",
 "battle_clear_10603_1": "Voice_Default_0.bank",
 "battle_clear_10604_1": "Voice_Default_0.bank",
 "battle_clear_10605_1": "Voice_Default_S2_4.bank",
 "battle_clear_10606_1": "Voice_Default_S2_4.bank",
 "battle_clear_10607_1": "Voice_Default_S2_4.bank",
 "battle_clear_10608_1": "Voice_Default_S3_4.bank",
 "battle_clear_10609_1": "Voice_Default_S4_4.bank",
 "battle_clear_10610_1": "Voice_Default_S5_2.bank",
 "battle_clear_10611_1": "Voice_Default_S5_4.bank",
 "battle_clear_10612_1": "Voice_Default_S5_4.bank",
 "battle_clear_10613_1": "Voice_Default_S6_4.bank",
 "battle_clear_10614_1": "Voice_Default_S7_3.bank",
 "battle_clear_10615_1": "Voice_Default_S7_4.bank",
 "battle_clear_10616_1": "Voice_Default_S7_4.bank",
 "battle_clear_10617_1": "Voice_Default_S8_3.bank",
 "battle_clear_10701_1": "Voice_Default_0.bank",
 "battle_clear_10702_1": "Voice_Default_0.bank",
 "battle_clear_10703_1": "Voice_Default_0.bank",
 "battle_clear_10704_1": "Voice_Default_0.bank",
 "battle_clear_10705_1": "Voice_Default_S2_2.bank",
 "battle_clear_10706_1": "Voice_Default_S2_4.bank",
 "battle_clear_10707_1": "Voice_Default_S3_3.bank",
 "battle_clear_10708_1": "Voice_Default_S3_4.bank",
 "battle_clear_10709_1": "Voice_Default_S4_4.bank",
 "battle_clear_10710_1": "Voice_Default_S4_4.bank",
 "battle_clear_10710_1_A": "Voice_Default_S4_4.bank",
 "battle_clear_10711_1": "Voice_Default_S5_4.bank",
 "battle_clear_10712_1": "Voice_Default_S5_4.bank",
 "battle_clear_10713_1": "Voice_Default_S6_4.bank",
 "battle_clear_10714_1": "Voice_Default_S6_4.bank",
 "battle_clear_10715_1": "Voice_Default_S7_4.bank",
 "battle_clear_10716_1": "Voice_Default_S7_4.bank",
 "battle_clear_10717_1": "Voice_Default_S8_3.bank",
 "battle_clear_10801_1": "Voice_Default_0.bank",
 "battle_clear_10802_1": "Voice_Default_0.bank",
 "battle_clear_10803_1": "Voice_Default_0.bank",
 "battle_clear_10804_1": "Voice_Default_0.bank",
 "battle_clear_10805_1": "Voice_Default_S2_3.bank",
 "battle_clear_10806_1": "Voice_Default_S2_4.bank",
 "battle_clear_10807_1": "Voice_Default_S2_4.bank",
 "battle_clear_10808_1": "Voice_Default_S3_4.bank",
 "battle_clear_10809_1": "Voice_Default_S4_3.bank",
 "battle_clear_10810_1": "Voice_Default_S4_4.bank",
 "battle_clear_10811_1": "Voice_Default_S5_4.bank",
 "battle_clear_10812_1": "Voice_Default_S6_3.bank",
 "battle_clear_10813_1": "Voice_Default_S6_4.bank",
 "battle_clear_10814_1": "Voice_Default_S7_3.bank",
 "battle_clear_10815_1": "Voice_Default_S7_4.bank",
 "battle_clear_10816_1": "Voice_Default_S8_1.bank",
 "battle_clear_10901_1": "Voice_Default_0.bank",
 "battle_clear_10902_1": "Voice_Default_0.bank",
 "battle_clear_10903_1": "Voice_Default_0.bank",
 "battle_clear_10904_1": "Voice_Default_0.bank",
 "battle_clear_10905_1": "Voice_Default_S2_1.bank",
 "battle_clear_10906_1": "Voice_Default_S2_4.bank",
 "battle_clear_10907_1": "Voice_Default_S2_4.bank",
 "battle_clear_10908_1": "Voice_Default_S3_4.bank",
 "battle_clear_10909_1": "Voice_Default_S4_4.bank",
 "battle_clear_10910_1": "Voice_Default_S4_4.bank",
 "battle_clear_10911_1": "Voice_Default_S5_3.bank",
 "battle_clear_10912_1": "Voice_Default_S6_1.bank",
 "battle_clear_10913_1": "Voice_Default_S6_3.bank",
 "battle_clear_10914_1": "Voice_Default_S6_4.bank",
 "battle_clear_10915_1": "Voice_Default_S7_4.bank",
 "battle_clear_10916_1": "Voice_Default_S7_4.bank",
 "battle_clear_10917_1": "Voice_Default_S8_2.bank",
 "battle_clear_11001_1": "Voice_Default_0.bank",
 "battle_clear_11002_1": "Voice_Default_0.bank",
 "battle_clear_11003_1": "Voice_Default_0.bank",
 "battle_clear_11004_1": "Voice_Default_0.bank",
 "battle_clear_11005_1": "Voice_Default_0.bank",
 "battle_clear_11006_1": "Voice_Default_S2_4.bank",
 "battle_clear_11007_1": "Voice_Default_S2_4.bank",
 "battle_clear_11008_1": "Voice_Default_S3_3.bank",
 "battle_clear_11009_1": "Voice_Default_S4_3.bank",
 "battle_clear_11010_1": "Voice_Default_S5_1.bank",
 "battle_clear_11011_1": "Voice_Default_S5_3.bank",
 "battle_clear_11012_1": "Voice_Default_S5_4.bank",
 "battle_clear_11013_1": "Voice_Default_S6_3.bank",
 "battle_clear_11014_1": "Voice_Default_S6_4.bank",
 "battle_clear_11015_1": "Voice_Default_S7_3.bank",
 "battle_clear_11016_1": "Voice_Default_S8_3.bank",
 "battle_clear_11017_1": "Voice_Default_S8_3.bank",
 "battle_clear_11101_1": "Voice_Default_0.bank",
 "battle_clear_11102_1": "Voice_Default_0.bank",
 "battle_clear_11103_1": "Voice_Default_0.bank",
 "battle_clear_11104_1": "Voice_Default_0.bank",
 "battle_clear_11105_1": "Voice_Default_S2_4.bank",
 "battle_clear_11106_1": "Voice_Default_S3_3.bank",
 "battle_clear_11107_1": "Voice_Default_S3_4.bank",
 "battle_clear_11108_1": "Voice_Default_S4_1.bank",
 "battle_clear_11109_1": "Voice_Default_S4_3.bank",
 "battle_clear_11110_1": "Voice_Default_S4_4.bank",
 "battle_clear_11111_1": "Voice_Default_S5_2.bank",
 "battle_clear_11112_1": "Voice_Default_S5_4.bank",
 "battle_clear_11113_1": "Voice_Default_S6_4.bank",
 "battle_clear_11114_1": "Voice_Default_S7_1.bank",
 "battle_clear_11115_1": "Voice_Default_S7_4.bank",
 "battle_clear_11116_1": "Voice_Default_S8_3.bank",
 "battle_clear_11201_1": "Voice_Default_0.bank",
 "battle_clear_11202_1": "Voice_Default_0.bank",
 "battle_clear_11203_1": "Voice_Default_0.bank",
 "battle_clear_11204_1": "Voice_Default_0.bank",
 "battle_clear_11205_1": "Voice_Default_S2_2.bank",
 "battle_clear_11206_1": "Voice_Default_S2_4.bank",
 "battle_clear_11207_1": "Voice_Default_S3_1.bank",
 "battle_clear_11208_1": "Voice_Default_S3_4.bank",
 "battle_clear_11209_1": "Voice_Default_S4_2.bank",
 "battle_clear_11210_1": "Voice_Default_S5_3.bank",
 "battle_clear_11211_1": "Voice_Default_S5_4.bank",
 "battle_clear_11212_1": "Voice_Default_S6_1.bank",
 "battle_clear_11213_1": "Voice_Default_S6_4.bank",
 "battle_clear_11214_1": "Voice_Default_S7_3.bank",
 "battle_clear_11215_1": "Voice_Default_S7_3.bank",
 "battle_clear_11216_1": "Voice_Default_S7_4.bank",
 "battle_clear_11217_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10101_1": "Voice_Default_0.bank",
 "battle_clear_ex_10102_1": "Voice_Default_0.bank",
 "battle_clear_ex_10103_1": "Voice_Default_0.bank",
 "battle_clear_ex_10104_1": "Voice_Default_S2_3.bank",
 "battle_clear_ex_10105_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10106_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10107_1": "Voice_Default_S3_3.bank",
 "battle_clear_ex_10108_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10109_1": "Voice_Default_S4_3.bank",
 "battle_clear_ex_10110_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10111_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10112_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10113_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_10114_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10115_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10116_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10117_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10201_1": "Voice_Default_0.bank",
 "battle_clear_ex_10202_1": "Voice_Default_0.bank",
 "battle_clear_ex_10203_1": "Voice_Default_0.bank",
 "battle_clear_ex_10204_1": "Voice_Default_0.bank",
 "battle_clear_ex_10205_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10206_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10207_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10208_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10209_1": "Voice_Default_S4_2.bank",
 "battle_clear_ex_10210_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10211_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10212_1": "Voice_Default_S6_2.bank",
 "battle_clear_ex_10213_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10214_1": "Voice_Default_S7_1.bank",
 "battle_clear_ex_10215_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10216_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10301_1": "Voice_Default_0.bank",
 "battle_clear_ex_10302_1": "Voice_Default_0.bank",
 "battle_clear_ex_10303_1": "Voice_Default_0.bank",
 "battle_clear_ex_10304_1": "Voice_Default_0.bank",
 "battle_clear_ex_10305_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10306_1": "Voice_Default_S3_2.bank",
 "battle_clear_ex_10307_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10308_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10309_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10310_1": "Voice_Default_S5_3.bank",
 "battle_clear_ex_10311_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10312_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_10313_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10314_1": "Voice_Default_S7_2.bank",
 "battle_clear_ex_10315_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10316_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10401_1": "Voice_Default_0.bank",
 "battle_clear_ex_10402_1": "Voice_Default_0.bank",
 "battle_clear_ex_10403_1": "Voice_Default_0.bank",
 "battle_clear_ex_10404_1": "Voice_Default_0.bank",
 "battle_clear_ex_10405_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10406_1": "Voice_Default_S3_1.bank",
 "battle_clear_ex_10407_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10408_1": "Voice_Default_S4_3.bank",
 "battle_clear_ex_10409_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10410_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10411_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10412_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10413_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10414_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10415_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10416_1": "Voice_Default_S8_1.bank",
 "battle_clear_ex_10501_1": "Voice_Default_0.bank",
 "battle_clear_ex_10502_1": "Voice_Default_0.bank",
 "battle_clear_ex_10503_1": "Voice_Default_0.bank",
 "battle_clear_ex_10504_1": "Voice_Default_0.bank",
 "battle_clear_ex_10505_1": "Voice_Default_S2_1.bank",
 "battle_clear_ex_10506_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10507_1": "Voice_Default_S3_2.bank",
 "battle_clear_ex_10508_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10509_1": "Voice_Default_S4_1.bank",
 "battle_clear_ex_10510_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10511_1": "Voice_Default_S5_1.bank",
 "battle_clear_ex_10512_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_10513_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10514_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10515_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10601_1": "Voice_Default_0.bank",
 "battle_clear_ex_10602_1": "Voice_Default_0.bank",
 "battle_clear_ex_10603_1": "Voice_Default_0.bank",
 "battle_clear_ex_10604_1": "Voice_Default_0.bank",
 "battle_clear_ex_10605_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10606_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10607_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10608_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10609_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10610_1": "Voice_Default_S5_2.bank",
 "battle_clear_ex_10611_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10612_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10613_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10614_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10615_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10616_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10617_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10701_1": "Voice_Default_0.bank",
 "battle_clear_ex_10702_1": "Voice_Default_0.bank",
 "battle_clear_ex_10703_1": "Voice_Default_0.bank",
 "battle_clear_ex_10704_1": "Voice_Default_0.bank",
 "battle_clear_ex_10705_1": "Voice_Default_S2_2.bank",
 "battle_clear_ex_10706_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10707_1": "Voice_Default_S3_3.bank",
 "battle_clear_ex_10708_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10709_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10710_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10710_1_A": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10711_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10712_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10713_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10714_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10715_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10716_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10717_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_10801_1": "Voice_Default_0.bank",
 "battle_clear_ex_10802_1": "Voice_Default_0.bank",
 "battle_clear_ex_10803_1": "Voice_Default_0.bank",
 "battle_clear_ex_10804_1": "Voice_Default_0.bank",
 "battle_clear_ex_10805_1": "Voice_Default_S2_3.bank",
 "battle_clear_ex_10806_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10807_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10808_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10809_1": "Voice_Default_S4_3.bank",
 "battle_clear_ex_10810_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10811_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_10812_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_10813_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10814_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_10815_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10816_1": "Voice_Default_S8_1.bank",
 "battle_clear_ex_10901_1": "Voice_Default_0.bank",
 "battle_clear_ex_10902_1": "Voice_Default_0.bank",
 "battle_clear_ex_10903_1": "Voice_Default_0.bank",
 "battle_clear_ex_10904_1": "Voice_Default_0.bank",
 "battle_clear_ex_10905_1": "Voice_Default_S2_1.bank",
 "battle_clear_ex_10906_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10907_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_10908_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_10909_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10910_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_10911_1": "Voice_Default_S5_3.bank",
 "battle_clear_ex_10912_1": "Voice_Default_S6_1.bank",
 "battle_clear_ex_10913_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_10914_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_10915_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10916_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_10917_1": "Voice_Default_S8_2.bank",
 "battle_clear_ex_11001_1": "Voice_Default_0.bank",
 "battle_clear_ex_11002_1": "Voice_Default_0.bank",
 "battle_clear_ex_11003_1": "Voice_Default_0.bank",
 "battle_clear_ex_11004_1": "Voice_Default_0.bank",
 "battle_clear_ex_11005_1": "Voice_Default_0.bank",
 "battle_clear_ex_11006_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_11007_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_11008_1": "Voice_Default_S3_3.bank",
 "battle_clear_ex_11009_1": "Voice_Default_S4_3.bank",
 "battle_clear_ex_11010_1": "Voice_Default_S5_1.bank",
 "battle_clear_ex_11011_1": "Voice_Default_S5_3.bank",
 "battle_clear_ex_11012_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_11013_1": "Voice_Default_S6_3.bank",
 "battle_clear_ex_11014_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_11015_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_11016_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_11017_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_11101_1": "Voice_Default_0.bank",
 "battle_clear_ex_11102_1": "Voice_Default_0.bank",
 "battle_clear_ex_11103_1": "Voice_Default_0.bank",
 "battle_clear_ex_11104_1": "Voice_Default_0.bank",
 "battle_clear_ex_11105_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_11106_1": "Voice_Default_S3_3.bank",
 "battle_clear_ex_11107_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_11108_1": "Voice_Default_S4_1.bank",
 "battle_clear_ex_11109_1": "Voice_Default_S4_3.bank",
 "battle_clear_ex_11110_1": "Voice_Default_S4_4.bank",
 "battle_clear_ex_11111_1": "Voice_Default_S5_2.bank",
 "battle_clear_ex_11112_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_11113_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_11114_1": "Voice_Default_S7_1.bank",
 "battle_clear_ex_11115_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_11116_1": "Voice_Default_S8_3.bank",
 "battle_clear_ex_11201_1": "Voice_Default_0.bank",
 "battle_clear_ex_11202_1": "Voice_Default_0.bank",
 "battle_clear_ex_11203_1": "Voice_Default_0.bank",
 "battle_clear_ex_11204_1": "Voice_Default_0.bank",
 "battle_clear_ex_11205_1": "Voice_Default_S2_2.bank",
 "battle_clear_ex_11206_1": "Voice_Default_S2_4.bank",
 "battle_clear_ex_11207_1": "Voice_Default_S3_1.bank",
 "battle_clear_ex_11208_1": "Voice_Default_S3_4.bank",
 "battle_clear_ex_11209_1": "Voice_Default_S4_2.bank",
 "battle_clear_ex_11210_1": "Voice_Default_S5_3.bank",
 "battle_clear_ex_11211_1": "Voice_Default_S5_4.bank",
 "battle_clear_ex_11212_1": "Voice_Default_S6_1.bank",
 "battle_clear_ex_11213_1": "Voice_Default_S6_4.bank",
 "battle_clear_ex_11214_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_11215_1": "Voice_Default_S7_3.bank",
 "battle_clear_ex_11216_1": "Voice_Default_S7_4.bank",
 "battle_clear_ex_11217_1": "Voice_Default_S8_3.bank",
 "battle_dead_10104_1": "Voice_Default_S2_3.bank",
 "battle_dead_10105_1": "Voice_Default_S2_4.bank",
 "battle_dead_10106_1": "Voice_Default_S2_4.bank",
 "battle_dead_10107_1": "Voice_Default_S3_3.bank",
 "battle_dead_10108_1": "Voice_Default_S3_4.bank",
 "battle_dead_10109_1": "Voice_Default_S4_3.bank",
 "battle_dead_10110_1": "Voice_Default_S4_4.bank",
 "battle_dead_10111_1": "Voice_Default_S5_4.bank",
 "battle_dead_10112_1": "Voice_Default_S5_4.bank",
 "battle_dead_10113_1": "Voice_Default_S6_3.bank",
 "battle_dead_10114_1": "Voice_Default_S6_4.bank",
 "battle_dead_10115_1": "Voice_Default_S7_3.bank",
 "battle_dead_10116_1": "Voice_Default_S7_4.bank",
 "battle_dead_10117_1": "Voice_Default_S8_3.bank",
 "battle_dead_10204_1": "Voice_Default_0.bank",
 "battle_dead_10205_1": "Voice_Default_S2_4.bank",
 "battle_dead_10206_1": "Voice_Default_S2_4.bank",
 "battle_dead_10207_1": "Voice_Default_S2_4.bank",
 "battle_dead_10208_1": "Voice_Default_S3_4.bank",
 "battle_dead_10209_1": "Voice_Default_S4_2.bank",
 "battle_dead_10210_1": "Voice_Default_S4_4.bank",
 "battle_dead_10211_1": "Voice_Default_S5_4.bank",
 "battle_dead_10212_1": "Voice_Default_S6_2.bank",
 "battle_dead_10213_1": "Voice_Default_S6_4.bank",
 "battle_dead_10214_1": "Voice_Default_S7_1.bank",
 "battle_dead_10216_1": "Voice_Default_S7_4.bank",
 "battle_dead_10304_1": "Voice_Default_0.bank",
 "battle_dead_10305_1": "Voice_Default_S2_4.bank",
 "battle_dead_10306_1": "Voice_Default_S3_2.bank",
 "battle_dead_10307_1": "Voice_Default_S3_4.bank",
 "battle_dead_10308_1": "Voice_Default_S3_4.bank",
 "battle_dead_10309_1": "Voice_Default_S4_4.bank",
 "battle_dead_10310_1": "Voice_Default_S5_3.bank",
 "battle_dead_10311_1": "Voice_Default_S5_4.bank",
 "battle_dead_10312_1": "Voice_Default_S6_3.bank",
 "battle_dead_10313_1": "Voice_Default_S6_4.bank",
 "battle_dead_10315_1": "Voice_Default_S8_3.bank",
 "battle_dead_10316_1": "Voice_Default_S8_3.bank",
 "battle_dead_10404_1": "Voice_Default_0.bank",
 "battle_dead_10405_1": "Voice_Default_S2_4.bank",
 "battle_dead_10406_1": "Voice_Default_S3_1.bank",
 "battle_dead_10407_1": "Voice_Default_S3_4.bank",
 "battle_dead_10408_1": "Voice_Default_S4_3.bank",
 "battle_dead_10409_1": "Voice_Default_S4_4.bank",
 "battle_dead_10410_1": "Voice_Default_S4_4.bank",
 "battle_dead_10411_1": "Voice_Default_S5_4.bank",
 "battle_dead_10412_1": "Voice_Default_S6_4.bank",
 "battle_dead_10413_1": "Voice_Default_S6_4.bank",
 "battle_dead_10414_1": "Voice_Default_S7_3.bank",
 "battle_dead_10415_1": "Voice_Default_S7_4.bank",
 "battle_dead_10416_1": "Voice_Default_S8_1.bank",
 "battle_dead_10504_1": "Voice_Default_0.bank",
 "battle_dead_10505_1": "Voice_Default_S2_1.bank",
 "battle_dead_10506_1": "Voice_Default_S2_4.bank",
 "battle_dead_10507_1": "Voice_Default_S3_2.bank",
 "battle_dead_10508_1": "Voice_Default_S3_4.bank",
 "battle_dead_10509_1": "Voice_Default_S4_1.bank",
 "battle_dead_10510_1": "Voice_Default_S4_4.bank",
 "battle_dead_10511_1": "Voice_Default_S5_1.bank",
 "battle_dead_10512_1": "Voice_Default_S6_3.bank",
 "battle_dead_10513_1": "Voice_Default_S6_4.bank",
 "battle_dead_10514_1": "Voice_Default_S7_3.bank",
 "battle_dead_10515_1": "Voice_Default_S7_4.bank",
 "battle_dead_10604_1": "Voice_Default_0.bank",
 "battle_dead_10605_1": "Voice_Default_S2_4.bank",
 "battle_dead_10606_1": "Voice_Default_S2_4.bank",
 "battle_dead_10607_1": "Voice_Default_S2_4.bank",
 "battle_dead_10608_1": "Voice_Default_S3_4.bank",
 "battle_dead_10609_1": "Voice_Default_S4_4.bank",
 "battle_dead_10610_1": "Voice_Default_S5_2.bank",
 "battle_dead_10611_1": "Voice_Default_S5_4.bank",
 "battle_dead_10612_1": "Voice_Default_S5_4.bank",
 "battle_dead_10613_1": "Voice_Default_S6_4.bank",
 "battle_dead_10614_1": "Voice_Default_S7_3.bank",
 "battle_dead_10615_1": "Voice_Default_S7_4.bank",
 "battle_dead_10616_1": "Voice_Default_S7_4.bank",
 "battle_dead_10617_1": "Voice_Default_S8_3.bank",
 "battle_dead_10704_1": "Voice_Default_0.bank",
 "battle_dead_10705_1": "Voice_Default_S2_2.bank",
 "battle_dead_10706_1": "Voice_Default_S2_4.bank",
 "battle_dead_10707_1": "Voice_Default_S3_3.bank",
 "battle_dead_10708_1": "Voice_Default_S3_4.bank",
 "battle_dead_10709_1": "Voice_Default_S4_4.bank",
 "battle_dead_10711_1": "Voice_Default_S5_4.bank",
 "battle_dead_10712_1": "Voice_Default_S5_4.bank",
 "battle_dead_10713_1": "Voice_Default_S6_4.bank",
 "battle_dead_10714_1": "Voice_Default_S6_4.bank",
 "battle_dead_10715_1": "Voice_Default_S7_4.bank",
 "battle_dead_10716_1": "Voice_Default_S7_4.bank",
 "battle_dead_10717_1": "Voice_Default_S8_3.bank",
 "battle_dead_10805_1": "Voice_Default_S2_3.bank",
 "battle_dead_10806_1": "Voice_Default_S2_4.bank",
 "battle_dead_10807_1": "Voice_Default_S2_4.bank",
 "battle_dead_10808_1": "Voice_Default_S3_4.bank",
 "battle_dead_10809_1": "Voice_Default_S4_3.bank",
 "battle_dead_10810_1": "Voice_Default_S4_4.bank",
 "battle_dead_10811_1": "Voice_Default_S5_4.bank",
 "battle_dead_10812_1": "Voice_Default_S6_3.bank",
 "battle_dead_10813_1": "Voice_Default_S6_4.bank",
 "battle_dead_10814_1": "Voice_Default_S7_3.bank",
 "battle_dead_10815_1": "Voice_Default_S7_4.bank",
 "battle_dead_10816_1": "Voice_Default_S8_1.bank",
 "battle_dead_10904_1": "Voice_Default_0.bank",
 "battle_dead_10905_1": "Voice_Default_S2_1.bank",
 "battle_dead_10906_1": "Voice_Default_S2_4.bank",
 "battle_dead_10907_1": "Voice_Default_S2_4.bank",
 "battle_dead_10908_1": "Voice_Default_S3_4.bank",
 "battle_dead_10909_1": "Voice_Default_S4_4.bank",
 "battle_dead_10910_1": "Voice_Default_S4_4.bank",
 "battle_dead_10910_2": "Voice_Default_S4_4.bank",
 "battle_dead_10911_1": "Voice_Default_S5_3.bank",
 "battle_dead_10912_1": "Voice_Default_S6_1.bank",
 "battle_dead_10913_1": "Voice_Default_S6_3.bank",
 "battle_dead_10914_1": "Voice_Default_S6_4.bank",
 "battle_dead_10916_1": "Voice_Default_S7_4.bank",
 "battle_dead_10917_1": "Voice_Default_S8_2.bank",
 "battle_dead_11005_1": "Voice_Default_0.bank",
 "battle_dead_11006_1": "Voice_Default_S2_4.bank",
 "battle_dead_11007_1": "Voice_Default_S2_4.bank",
 "battle_dead_11008_1": "Voice_Default_S3_3.bank",
 "battle_dead_11010_1": "Voice_Default_S5_1.bank",
 "battle_dead_11011_1": "Voice_Default_S5_3.bank",
 "battle_dead_11011_2": "Voice_Default_S5_3.bank",
 "battle_dead_11012_1": "Voice_Default_S5_4.bank",
 "battle_dead_11013_1": "Voice_Default_S6_3.bank",
 "battle_dead_11014_1": "Voice_Default_S6_4.bank",
 "battle_dead_11015_1": "Voice_Default_S7_3.bank",
 "battle_dead_11017_1": "Voice_Default_S8_3.bank",
 "battle_dead_11104_1": "Voice_Default_0.bank",
 "battle_dead_11105_1": "Voice_Default_S2_4.bank",
 "battle_dead_11106_1": "Voice_Default_S3_3.bank",
 "battle_dead_11107_1": "Voice_Default_S3_4.bank",
 "battle_dead_11108_1": "Voice_Default_S4_1.bank",
 "battle_dead_11109_1": "Voice_Default_S4_3.bank",
 "battle_dead_11110_1": "Voice_Default_S4_4.bank",
 "battle_dead_11111_1": "Voice_Default_S5_2.bank",
 "battle_dead_11112_1": "Voice_Default_S5_4.bank",
 "battle_dead_11113_1": "Voice_Default_S6_4.bank",
 "battle_dead_11114_1": "Voice_Default_S7_1.bank",
 "battle_dead_11115_1": "Voice_Default_S7_4.bank",
 "battle_dead_11116_1": "Voice_Default_S8_3.bank",
 "battle_dead_11204_1": "Voice_Default_0.bank",
 "battle_dead_11205_1": "Voice_Default_S2_2.bank",
 "battle_dead_11206_1": "Voice_Default_S2_4.bank",
 "battle_dead_11207_1": "Voice_Default_S3_1.bank",
 "battle_dead_11208_1": "Voice_Default_S3_4.bank",
 "battle_dead_11209_1": "Voice_Default_S4_2.bank",
 "battle_dead_11210_1": "Voice_Default_S5_3.bank",
 "battle_dead_11211_1": "Voice_Default_S5_4.bank",
 "battle_dead_11212_1": "Voice_Default_S6_1.bank",
 "battle_dead_11213_1": "Voice_Default_S6_4.bank",
 "battle_dead_11214_1": "Voice_Default_S7_3.bank",
 "battle_dead_11215_1": "Voice_Default_S7_3.bank",
 "battle_dead_11216_1": "Voice_Default_S7_4.bank",
 "battle_dead_11217_1": "Voice_Default_S8_3.bank",
 "battle_dead_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10101_1": "Voice_Default_0.bank",
 "battle_defeat_10102_1": "Voice_Default_0.bank",
 "battle_defeat_10103_1": "Voice_Default_0.bank",
 "battle_defeat_10104_1": "Voice_Default_S2_3.bank",
 "battle_defeat_10105_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10106_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10107_1": "Voice_Default_S3_3.bank",
 "battle_defeat_10108_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10109_1": "Voice_Default_S4_3.bank",
 "battle_defeat_10110_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10111_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10112_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10113_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10114_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10115_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10116_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10117_1": "Voice_Default_S8_3.bank",
 "battle_defeat_10201_1": "Voice_Default_0.bank",
 "battle_defeat_10202_1": "Voice_Default_0.bank",
 "battle_defeat_10203_1": "Voice_Default_0.bank",
 "battle_defeat_10204_1": "Voice_Default_0.bank",
 "battle_defeat_10205_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10206_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10207_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10208_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10209_1": "Voice_Default_S4_2.bank",
 "battle_defeat_10210_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10211_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10212_1": "Voice_Default_S6_2.bank",
 "battle_defeat_10213_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10214_1": "Voice_Default_S7_1.bank",
 "battle_defeat_10215_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10216_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10301_1": "Voice_Default_0.bank",
 "battle_defeat_10302_1": "Voice_Default_0.bank",
 "battle_defeat_10303_1": "Voice_Default_0.bank",
 "battle_defeat_10304_1": "Voice_Default_0.bank",
 "battle_defeat_10305_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10306_1": "Voice_Default_S3_2.bank",
 "battle_defeat_10307_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10308_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10309_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10310_1": "Voice_Default_S5_3.bank",
 "battle_defeat_10311_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10312_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10313_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10314_1": "Voice_Default_S7_2.bank",
 "battle_defeat_10315_1": "Voice_Default_S8_3.bank",
 "battle_defeat_10316_1": "Voice_Default_S8_3.bank",
 "battle_defeat_10401_1": "Voice_Default_0.bank",
 "battle_defeat_10402_1": "Voice_Default_0.bank",
 "battle_defeat_10403_1": "Voice_Default_0.bank",
 "battle_defeat_10404_1": "Voice_Default_0.bank",
 "battle_defeat_10405_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10406_1": "Voice_Default_S3_1.bank",
 "battle_defeat_10407_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10408_1": "Voice_Default_S4_3.bank",
 "battle_defeat_10409_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10410_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10411_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10412_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10413_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10414_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10415_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10416_1": "Voice_Default_S8_1.bank",
 "battle_defeat_10501_1": "Voice_Default_0.bank",
 "battle_defeat_10502_1": "Voice_Default_0.bank",
 "battle_defeat_10503_1": "Voice_Default_0.bank",
 "battle_defeat_10504_1": "Voice_Default_0.bank",
 "battle_defeat_10505_1": "Voice_Default_S2_1.bank",
 "battle_defeat_10506_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10507_1": "Voice_Default_S3_2.bank",
 "battle_defeat_10508_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10509_1": "Voice_Default_S4_1.bank",
 "battle_defeat_10510_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10511_1": "Voice_Default_S5_1.bank",
 "battle_defeat_10512_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10513_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10514_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10515_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10601_1": "Voice_Default_0.bank",
 "battle_defeat_10602_1": "Voice_Default_0.bank",
 "battle_defeat_10603_1": "Voice_Default_0.bank",
 "battle_defeat_10604_1": "Voice_Default_0.bank",
 "battle_defeat_10605_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10606_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10607_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10608_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10609_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10610_1": "Voice_Default_S5_2.bank",
 "battle_defeat_10611_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10612_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10613_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10614_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10615_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10616_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10617_1": "Voice_Default_S8_3.bank",
 "battle_defeat_10701_1": "Voice_Default_0.bank",
 "battle_defeat_10702_1": "Voice_Default_0.bank",
 "battle_defeat_10703_1": "Voice_Default_0.bank",
 "battle_defeat_10704_1": "Voice_Default_0.bank",
 "battle_defeat_10705_1": "Voice_Default_S2_2.bank",
 "battle_defeat_10706_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10707_1": "Voice_Default_S3_3.bank",
 "battle_defeat_10708_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10709_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10710_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10711_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10712_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10713_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10714_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10715_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10716_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10717_1": "Voice_Default_S8_3.bank",
 "battle_defeat_10801_1": "Voice_Default_0.bank",
 "battle_defeat_10802_1": "Voice_Default_0.bank",
 "battle_defeat_10803_1": "Voice_Default_0.bank",
 "battle_defeat_10804_1": "Voice_Default_0.bank",
 "battle_defeat_10805_1": "Voice_Default_S2_3.bank",
 "battle_defeat_10806_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10807_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10808_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10809_1": "Voice_Default_S4_3.bank",
 "battle_defeat_10810_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10811_1": "Voice_Default_S5_4.bank",
 "battle_defeat_10812_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10813_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10814_1": "Voice_Default_S7_3.bank",
 "battle_defeat_10815_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10816_1": "Voice_Default_S8_1.bank",
 "battle_defeat_10901_1": "Voice_Default_0.bank",
 "battle_defeat_10902_1": "Voice_Default_0.bank",
 "battle_defeat_10903_1": "Voice_Default_0.bank",
 "battle_defeat_10904_1": "Voice_Default_0.bank",
 "battle_defeat_10905_1": "Voice_Default_S2_1.bank",
 "battle_defeat_10906_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10907_1": "Voice_Default_S2_4.bank",
 "battle_defeat_10908_1": "Voice_Default_S3_4.bank",
 "battle_defeat_10909_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10910_1": "Voice_Default_S4_4.bank",
 "battle_defeat_10911_1": "Voice_Default_S5_3.bank",
 "battle_defeat_10912_1": "Voice_Default_S6_1.bank",
 "battle_defeat_10913_1": "Voice_Default_S6_3.bank",
 "battle_defeat_10914_1": "Voice_Default_S6_4.bank",
 "battle_defeat_10915_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10916_1": "Voice_Default_S7_4.bank",
 "battle_defeat_10917_1": "Voice_Default_S8_2.bank",
 "battle_defeat_11001_1": "Voice_Default_0.bank",
 "battle_defeat_11002_1": "Voice_Default_0.bank",
 "battle_defeat_11003_1": "Voice_Default_0.bank",
 "battle_defeat_11004_1": "Voice_Default_0.bank",
 "battle_defeat_11005_1": "Voice_Default_0.bank",
 "battle_defeat_11006_1": "Voice_Default_S2_4.bank",
 "battle_defeat_11007_1": "Voice_Default_S2_4.bank",
 "battle_defeat_11008_1": "Voice_Default_S3_3.bank",
 "battle_defeat_11009_1": "Voice_Default_S4_3.bank",
 "battle_defeat_11010_1": "Voice_Default_S5_1.bank",
 "battle_defeat_11011_1": "Voice_Default_S5_3.bank",
 "battle_defeat_11012_1": "Voice_Default_S5_4.bank",
 "battle_defeat_11013_1": "Voice_Default_S6_3.bank",
 "battle_defeat_11014_1": "Voice_Default_S6_4.bank",
 "battle_defeat_11015_1": "Voice_Default_S7_3.bank",
 "battle_defeat_11016_1": "Voice_Default_S8_3.bank",
 "battle_defeat_11017_1": "Voice_Default_S8_3.bank",
 "battle_defeat_11101_1": "Voice_Default_0.bank",
 "battle_defeat_11102_1": "Voice_Default_0.bank",
 "battle_defeat_11103_1": "Voice_Default_0.bank",
 "battle_defeat_11104_1": "Voice_Default_0.bank",
 "battle_defeat_11105_1": "Voice_Default_S2_4.bank",
 "battle_defeat_11106_1": "Voice_Default_S3_3.bank",
 "battle_defeat_11107_1": "Voice_Default_S3_4.bank",
 "battle_defeat_11108_1": "Voice_Default_S4_1.bank",
 "battle_defeat_11109_1": "Voice_Default_S4_3.bank",
 "battle_defeat_11110_1": "Voice_Default_S4_4.bank",
 "battle_defeat_11111_1": "Voice_Default_S5_2.bank",
 "battle_defeat_11112_1": "Voice_Default_S5_4.bank",
 "battle_defeat_11113_1": "Voice_Default_S6_4.bank",
 "battle_defeat_11114_1": "Voice_Default_S7_1.bank",
 "battle_defeat_11115_1": "Voice_Default_S7_4.bank",
 "battle_defeat_11116_1": "Voice_Default_S8_3.bank",
 "battle_defeat_11201_1": "Voice_Default_0.bank",
 "battle_defeat_11202_1": "Voice_Default_0.bank",
 "battle_defeat_11203_1": "Voice_Default_0.bank",
 "battle_defeat_11204_1": "Voice_Default_0.bank",
 "battle_defeat_11205_1": "Voice_Default_S2_2.bank",
 "battle_defeat_11206_1": "Voice_Default_S2_4.bank",
 "battle_defeat_11207_1": "Voice_Default_S3_1.bank",
 "battle_defeat_11208_1": "Voice_Default_S3_4.bank",
 "battle_defeat_11209_1": "Voice_Default_S4_2.bank",
 "battle_defeat_11210_1": "Voice_Default_S5_3.bank",
 "battle_defeat_11211_1": "Voice_Default_S5_4.bank",
 "battle_defeat_11212_1": "Voice_Default_S6_1.bank",
 "battle_defeat_11213_1": "Voice_Default_S6_4.bank",
 "battle_defeat_11214_1": "Voice_Default_S7_3.bank",
 "battle_defeat_11215_1": "Voice_Default_S7_3.bank",
 "battle_defeat_11216_1": "Voice_Default_S7_4.bank",
 "battle_defeat_11217_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10101_1": "Voice_Default_0.bank",
 "battle_endcommand_10102_1": "Voice_Default_0.bank",
 "battle_endcommand_10103_1": "Voice_Default_0.bank",
 "battle_endcommand_10104_1": "Voice_Default_S2_3.bank",
 "battle_endcommand_10105_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10106_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10107_1": "Voice_Default_S3_3.bank",
 "battle_endcommand_10108_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10109_1": "Voice_Default_S4_3.bank",
 "battle_endcommand_10110_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10111_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10112_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10113_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_10114_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10115_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_10116_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10117_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10201_1": "Voice_Default_0.bank",
 "battle_endcommand_10202_1": "Voice_Default_0.bank",
 "battle_endcommand_10203_1": "Voice_Default_0.bank",
 "battle_endcommand_10204_1": "Voice_Default_0.bank",
 "battle_endcommand_10205_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10206_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10207_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10208_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10209_1": "Voice_Default_S4_2.bank",
 "battle_endcommand_10210_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10211_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10212_1": "Voice_Default_S6_2.bank",
 "battle_endcommand_10213_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10214_1": "Voice_Default_S7_1.bank",
 "battle_endcommand_10301_1": "Voice_Default_0.bank",
 "battle_endcommand_10302_1": "Voice_Default_0.bank",
 "battle_endcommand_10303_1": "Voice_Default_0.bank",
 "battle_endcommand_10304_1": "Voice_Default_0.bank",
 "battle_endcommand_10305_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10306_1": "Voice_Default_S3_2.bank",
 "battle_endcommand_10307_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10308_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10309_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10310_1": "Voice_Default_S5_3.bank",
 "battle_endcommand_10311_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10312_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_10313_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10315_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10316_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10402_1": "Voice_Default_0.bank",
 "battle_endcommand_10403_1": "Voice_Default_0.bank",
 "battle_endcommand_10404_1": "Voice_Default_0.bank",
 "battle_endcommand_10405_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10406_1": "Voice_Default_S3_1.bank",
 "battle_endcommand_10407_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10408_1": "Voice_Default_S4_3.bank",
 "battle_endcommand_10409_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10410_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10411_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10412_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10413_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10414_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_10415_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10416_1": "Voice_Default_S8_1.bank",
 "battle_endcommand_10501_1": "Voice_Default_0.bank",
 "battle_endcommand_10502_1": "Voice_Default_0.bank",
 "battle_endcommand_10503_1": "Voice_Default_0.bank",
 "battle_endcommand_10504_1": "Voice_Default_0.bank",
 "battle_endcommand_10505_1": "Voice_Default_S2_1.bank",
 "battle_endcommand_10506_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10507_1": "Voice_Default_S3_2.bank",
 "battle_endcommand_10508_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10509_1": "Voice_Default_S4_1.bank",
 "battle_endcommand_10510_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10511_1": "Voice_Default_S5_1.bank",
 "battle_endcommand_10512_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_10513_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10514_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_10515_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10601_1": "Voice_Default_0.bank",
 "battle_endcommand_10602_1": "Voice_Default_0.bank",
 "battle_endcommand_10603_1": "Voice_Default_0.bank",
 "battle_endcommand_10604_1": "Voice_Default_0.bank",
 "battle_endcommand_10605_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10606_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10607_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10608_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10609_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10610_1": "Voice_Default_S5_2.bank",
 "battle_endcommand_10611_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10612_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10613_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10614_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_10615_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10616_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10617_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10702_1": "Voice_Default_0.bank",
 "battle_endcommand_10703_1": "Voice_Default_0.bank",
 "battle_endcommand_10704_1": "Voice_Default_0.bank",
 "battle_endcommand_10705_1": "Voice_Default_S2_2.bank",
 "battle_endcommand_10706_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10707_1": "Voice_Default_S3_3.bank",
 "battle_endcommand_10708_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10709_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10711_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10712_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10713_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10714_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10715_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10716_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10717_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_10801_1": "Voice_Default_0.bank",
 "battle_endcommand_10802_1": "Voice_Default_0.bank",
 "battle_endcommand_10803_1": "Voice_Default_0.bank",
 "battle_endcommand_10804_1": "Voice_Default_0.bank",
 "battle_endcommand_10805_1": "Voice_Default_S2_3.bank",
 "battle_endcommand_10806_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10807_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10808_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10809_1": "Voice_Default_S4_3.bank",
 "battle_endcommand_10810_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10811_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_10812_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_10813_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10814_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_10815_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10816_1": "Voice_Default_S8_1.bank",
 "battle_endcommand_10901_1": "Voice_Default_0.bank",
 "battle_endcommand_10902_1": "Voice_Default_0.bank",
 "battle_endcommand_10903_1": "Voice_Default_0.bank",
 "battle_endcommand_10904_1": "Voice_Default_0.bank",
 "battle_endcommand_10905_1": "Voice_Default_S2_1.bank",
 "battle_endcommand_10906_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10907_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_10908_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_10909_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10910_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_10911_1": "Voice_Default_S5_3.bank",
 "battle_endcommand_10912_1": "Voice_Default_S6_1.bank",
 "battle_endcommand_10913_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_10914_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_10916_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_10917_1": "Voice_Default_S8_2.bank",
 "battle_endcommand_11001_1": "Voice_Default_0.bank",
 "battle_endcommand_11002_1": "Voice_Default_0.bank",
 "battle_endcommand_11003_1": "Voice_Default_0.bank",
 "battle_endcommand_11004_1": "Voice_Default_0.bank",
 "battle_endcommand_11005_1": "Voice_Default_0.bank",
 "battle_endcommand_11006_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_11007_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_11008_1": "Voice_Default_S3_3.bank",
 "battle_endcommand_11010_1": "Voice_Default_S5_1.bank",
 "battle_endcommand_11011_1": "Voice_Default_S5_3.bank",
 "battle_endcommand_11012_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_11013_1": "Voice_Default_S6_3.bank",
 "battle_endcommand_11014_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_11015_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_11017_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_11101_1": "Voice_Default_0.bank",
 "battle_endcommand_11102_1": "Voice_Default_0.bank",
 "battle_endcommand_11103_1": "Voice_Default_0.bank",
 "battle_endcommand_11104_1": "Voice_Default_0.bank",
 "battle_endcommand_11105_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_11106_1": "Voice_Default_S3_3.bank",
 "battle_endcommand_11107_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_11108_1": "Voice_Default_S4_1.bank",
 "battle_endcommand_11109_1": "Voice_Default_S4_3.bank",
 "battle_endcommand_11110_1": "Voice_Default_S4_4.bank",
 "battle_endcommand_11111_1": "Voice_Default_S5_2.bank",
 "battle_endcommand_11112_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_11113_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_11114_1": "Voice_Default_S7_1.bank",
 "battle_endcommand_11115_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_11116_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_11201_1": "Voice_Default_0.bank",
 "battle_endcommand_11202_1": "Voice_Default_0.bank",
 "battle_endcommand_11203_1": "Voice_Default_0.bank",
 "battle_endcommand_11204_1": "Voice_Default_0.bank",
 "battle_endcommand_11205_1": "Voice_Default_S2_2.bank",
 "battle_endcommand_11206_1": "Voice_Default_S2_4.bank",
 "battle_endcommand_11207_1": "Voice_Default_S3_1.bank",
 "battle_endcommand_11208_1": "Voice_Default_S3_4.bank",
 "battle_endcommand_11209_1": "Voice_Default_S4_2.bank",
 "battle_endcommand_11210_1": "Voice_Default_S5_3.bank",
 "battle_endcommand_11211_1": "Voice_Default_S5_4.bank",
 "battle_endcommand_11212_1": "Voice_Default_S6_1.bank",
 "battle_endcommand_11213_1": "Voice_Default_S6_4.bank",
 "battle_endcommand_11214_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_11215_1": "Voice_Default_S7_3.bank",
 "battle_endcommand_11216_1": "Voice_Default_S7_4.bank",
 "battle_endcommand_11217_1": "Voice_Default_S8_3.bank",
 "battle_endcommand_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10101_1": "Voice_Default_0.bank",
 "battle_enemy_break_10102_1": "Voice_Default_0.bank",
 "battle_enemy_break_10103_1": "Voice_Default_0.bank",
 "battle_enemy_break_10104_1": "Voice_Default_S2_3.bank",
 "battle_enemy_break_10105_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10106_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10107_1": "Voice_Default_S3_3.bank",
 "battle_enemy_break_10108_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10109_1": "Voice_Default_S4_3.bank",
 "battle_enemy_break_10110_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10111_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10112_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10113_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10114_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10115_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_10116_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10117_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_10201_1": "Voice_Default_0.bank",
 "battle_enemy_break_10202_1": "Voice_Default_0.bank",
 "battle_enemy_break_10203_1": "Voice_Default_0.bank",
 "battle_enemy_break_10204_1": "Voice_Default_0.bank",
 "battle_enemy_break_10205_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10206_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10207_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10208_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10209_1": "Voice_Default_S4_2.bank",
 "battle_enemy_break_10210_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10211_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10212_1": "Voice_Default_S6_2.bank",
 "battle_enemy_break_10213_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10214_1": "Voice_Default_S7_1.bank",
 "battle_enemy_break_10216_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10301_1": "Voice_Default_0.bank",
 "battle_enemy_break_10302_1": "Voice_Default_0.bank",
 "battle_enemy_break_10303_1": "Voice_Default_0.bank",
 "battle_enemy_break_10304_1": "Voice_Default_0.bank",
 "battle_enemy_break_10305_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10306_1": "Voice_Default_S3_2.bank",
 "battle_enemy_break_10307_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10308_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10309_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10310_1": "Voice_Default_S5_3.bank",
 "battle_enemy_break_10311_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10312_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10313_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10315_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_10316_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_10402_1": "Voice_Default_0.bank",
 "battle_enemy_break_10403_1": "Voice_Default_0.bank",
 "battle_enemy_break_10404_1": "Voice_Default_0.bank",
 "battle_enemy_break_10405_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10406_1": "Voice_Default_S3_1.bank",
 "battle_enemy_break_10407_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10408_1": "Voice_Default_S4_3.bank",
 "battle_enemy_break_10409_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10410_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10411_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10412_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10413_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10414_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_10415_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10416_1": "Voice_Default_S8_1.bank",
 "battle_enemy_break_10501_1": "Voice_Default_0.bank",
 "battle_enemy_break_10502_1": "Voice_Default_0.bank",
 "battle_enemy_break_10503_1": "Voice_Default_0.bank",
 "battle_enemy_break_10504_1": "Voice_Default_0.bank",
 "battle_enemy_break_10505_1": "Voice_Default_S2_1.bank",
 "battle_enemy_break_10506_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10507_1": "Voice_Default_S3_2.bank",
 "battle_enemy_break_10508_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10509_1": "Voice_Default_S4_1.bank",
 "battle_enemy_break_10510_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10511_1": "Voice_Default_S5_1.bank",
 "battle_enemy_break_10512_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10513_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10514_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_10515_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10601_1": "Voice_Default_0.bank",
 "battle_enemy_break_10602_1": "Voice_Default_0.bank",
 "battle_enemy_break_10603_1": "Voice_Default_0.bank",
 "battle_enemy_break_10604_1": "Voice_Default_0.bank",
 "battle_enemy_break_10605_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10606_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10607_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10608_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10609_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10610_1": "Voice_Default_S5_2.bank",
 "battle_enemy_break_10611_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10612_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10613_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10614_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_10615_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10616_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10617_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_10702_1": "Voice_Default_0.bank",
 "battle_enemy_break_10703_1": "Voice_Default_0.bank",
 "battle_enemy_break_10704_1": "Voice_Default_0.bank",
 "battle_enemy_break_10705_1": "Voice_Default_S2_2.bank",
 "battle_enemy_break_10706_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10707_1": "Voice_Default_S3_3.bank",
 "battle_enemy_break_10708_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10709_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10711_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10712_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10713_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10714_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10715_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10716_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10717_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_10801_1": "Voice_Default_0.bank",
 "battle_enemy_break_10802_1": "Voice_Default_0.bank",
 "battle_enemy_break_10803_1": "Voice_Default_0.bank",
 "battle_enemy_break_10804_1": "Voice_Default_0.bank",
 "battle_enemy_break_10805_1": "Voice_Default_S2_3.bank",
 "battle_enemy_break_10806_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10807_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10808_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10809_1": "Voice_Default_S4_3.bank",
 "battle_enemy_break_10810_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10811_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_10812_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10813_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10814_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_10815_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10816_1": "Voice_Default_S8_1.bank",
 "battle_enemy_break_10901_1": "Voice_Default_0.bank",
 "battle_enemy_break_10902_1": "Voice_Default_0.bank",
 "battle_enemy_break_10903_1": "Voice_Default_0.bank",
 "battle_enemy_break_10904_1": "Voice_Default_0.bank",
 "battle_enemy_break_10905_1": "Voice_Default_S2_1.bank",
 "battle_enemy_break_10906_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10907_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_10908_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_10909_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10910_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_10911_1": "Voice_Default_S5_3.bank",
 "battle_enemy_break_10912_1": "Voice_Default_S6_1.bank",
 "battle_enemy_break_10913_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_10914_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_10916_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_10917_1": "Voice_Default_S8_2.bank",
 "battle_enemy_break_11001_1": "Voice_Default_0.bank",
 "battle_enemy_break_11002_1": "Voice_Default_0.bank",
 "battle_enemy_break_11003_1": "Voice_Default_0.bank",
 "battle_enemy_break_11004_1": "Voice_Default_0.bank",
 "battle_enemy_break_11005_1": "Voice_Default_0.bank",
 "battle_enemy_break_11006_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_11007_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_11008_1": "Voice_Default_S3_3.bank",
 "battle_enemy_break_11010_1": "Voice_Default_S5_1.bank",
 "battle_enemy_break_11011_1": "Voice_Default_S5_3.bank",
 "battle_enemy_break_11012_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_11013_1": "Voice_Default_S6_3.bank",
 "battle_enemy_break_11014_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_11015_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_11017_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_11101_1": "Voice_Default_0.bank",
 "battle_enemy_break_11102_1": "Voice_Default_0.bank",
 "battle_enemy_break_11103_1": "Voice_Default_0.bank",
 "battle_enemy_break_11104_1": "Voice_Default_0.bank",
 "battle_enemy_break_11105_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_11106_1": "Voice_Default_S3_3.bank",
 "battle_enemy_break_11107_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_11108_1": "Voice_Default_S4_1.bank",
 "battle_enemy_break_11109_1": "Voice_Default_S4_3.bank",
 "battle_enemy_break_11110_1": "Voice_Default_S4_4.bank",
 "battle_enemy_break_11111_1": "Voice_Default_S5_2.bank",
 "battle_enemy_break_11112_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_11113_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_11114_1": "Voice_Default_S7_1.bank",
 "battle_enemy_break_11115_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_11116_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_11201_1": "Voice_Default_0.bank",
 "battle_enemy_break_11202_1": "Voice_Default_0.bank",
 "battle_enemy_break_11203_1": "Voice_Default_0.bank",
 "battle_enemy_break_11204_1": "Voice_Default_0.bank",
 "battle_enemy_break_11205_1": "Voice_Default_S2_2.bank",
 "battle_enemy_break_11206_1": "Voice_Default_S2_4.bank",
 "battle_enemy_break_11207_1": "Voice_Default_S3_1.bank",
 "battle_enemy_break_11208_1": "Voice_Default_S3_4.bank",
 "battle_enemy_break_11209_1": "Voice_Default_S4_2.bank",
 "battle_enemy_break_11210_1": "Voice_Default_S5_3.bank",
 "battle_enemy_break_11211_1": "Voice_Default_S5_4.bank",
 "battle_enemy_break_11212_1": "Voice_Default_S6_1.bank",
 "battle_enemy_break_11213_1": "Voice_Default_S6_4.bank",
 "battle_enemy_break_11214_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_11215_1": "Voice_Default_S7_3.bank",
 "battle_enemy_break_11216_1": "Voice_Default_S7_4.bank",
 "battle_enemy_break_11217_1": "Voice_Default_S8_3.bank",
 "battle_enemy_break_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battle_kill_10101_1": "Voice_Default_0.bank",
 "battle_kill_10102_1": "Voice_Default_0.bank",
 "battle_kill_10103_1": "Voice_Default_0.bank",
 "battle_kill_10104_1": "Voice_Default_S2_3.bank",
 "battle_kill_10105_1": "Voice_Default_S2_4.bank",
 "battle_kill_10106_1": "Voice_Default_S2_4.bank",
 "battle_kill_10107_1": "Voice_Default_S3_3.bank",
 "battle_kill_10108_1": "Voice_Default_S3_4.bank",
 "battle_kill_10109_1": "Voice_Default_S4_3.bank",
 "battle_kill_10110_1": "Voice_Default_S4_4.bank",
 "battle_kill_10111_1": "Voice_Default_S5_4.bank",
 "battle_kill_10112_1": "Voice_Default_S5_4.bank",
 "battle_kill_10113_1": "Voice_Default_S6_3.bank",
 "battle_kill_10114_1": "Voice_Default_S6_4.bank",
 "battle_kill_10115_1": "Voice_Default_S7_3.bank",
 "battle_kill_10116_1": "Voice_Default_S7_4.bank",
 "battle_kill_10117_1": "Voice_Default_S8_3.bank",
 "battle_kill_10201_1": "Voice_Default_0.bank",
 "battle_kill_10202_1": "Voice_Default_0.bank",
 "battle_kill_10203_1": "Voice_Default_0.bank",
 "battle_kill_10204_1": "Voice_Default_0.bank",
 "battle_kill_10205_1": "Voice_Default_S2_4.bank",
 "battle_kill_10206_1": "Voice_Default_S2_4.bank",
 "battle_kill_10207_1": "Voice_Default_S2_4.bank",
 "battle_kill_10208_1": "Voice_Default_S3_4.bank",
 "battle_kill_10209_1": "Voice_Default_S4_2.bank",
 "battle_kill_10210_1": "Voice_Default_S4_4.bank",
 "battle_kill_10211_1": "Voice_Default_S5_4.bank",
 "battle_kill_10212_1": "Voice_Default_S6_2.bank",
 "battle_kill_10213_1": "Voice_Default_S6_4.bank",
 "battle_kill_10214_1": "Voice_Default_S7_1.bank",
 "battle_kill_10216_1": "Voice_Default_S7_4.bank",
 "battle_kill_10301_1": "Voice_Default_0.bank",
 "battle_kill_10302_1": "Voice_Default_0.bank",
 "battle_kill_10303_1": "Voice_Default_0.bank",
 "battle_kill_10304_1": "Voice_Default_0.bank",
 "battle_kill_10305_1": "Voice_Default_S2_4.bank",
 "battle_kill_10306_1": "Voice_Default_S3_2.bank",
 "battle_kill_10307_1": "Voice_Default_S3_4.bank",
 "battle_kill_10308_1": "Voice_Default_S3_4.bank",
 "battle_kill_10309_1": "Voice_Default_S4_4.bank",
 "battle_kill_10310_1": "Voice_Default_S5_3.bank",
 "battle_kill_10311_1": "Voice_Default_S5_4.bank",
 "battle_kill_10312_1": "Voice_Default_S6_3.bank",
 "battle_kill_10313_1": "Voice_Default_S6_4.bank",
 "battle_kill_10315_1": "Voice_Default_S8_3.bank",
 "battle_kill_10316_1": "Voice_Default_S8_3.bank",
 "battle_kill_10402_1": "Voice_Default_0.bank",
 "battle_kill_10403_1": "Voice_Default_0.bank",
 "battle_kill_10404_1": "Voice_Default_0.bank",
 "battle_kill_10405_1": "Voice_Default_S2_4.bank",
 "battle_kill_10406_1": "Voice_Default_S3_1.bank",
 "battle_kill_10407_1": "Voice_Default_S3_4.bank",
 "battle_kill_10408_1": "Voice_Default_S4_3.bank",
 "battle_kill_10409_1": "Voice_Default_S4_4.bank",
 "battle_kill_10410_1": "Voice_Default_S4_4.bank",
 "battle_kill_10411_1": "Voice_Default_S5_4.bank",
 "battle_kill_10412_1": "Voice_Default_S6_4.bank",
 "battle_kill_10413_1": "Voice_Default_S6_4.bank",
 "battle_kill_10414_1": "Voice_Default_S7_3.bank",
 "battle_kill_10415_1": "Voice_Default_S7_4.bank",
 "battle_kill_10416_1": "Voice_Default_S8_1.bank",
 "battle_kill_10501_1": "Voice_Default_0.bank",
 "battle_kill_10502_1": "Voice_Default_0.bank",
 "battle_kill_10503_1": "Voice_Default_0.bank",
 "battle_kill_10504_1": "Voice_Default_0.bank",
 "battle_kill_10505_1": "Voice_Default_S2_1.bank",
 "battle_kill_10506_1": "Voice_Default_S2_4.bank",
 "battle_kill_10507_1": "Voice_Default_S3_2.bank",
 "battle_kill_10508_1": "Voice_Default_S3_4.bank",
 "battle_kill_10509_1": "Voice_Default_S4_1.bank",
 "battle_kill_10510_1": "Voice_Default_S4_4.bank",
 "battle_kill_10511_1": "Voice_Default_S5_1.bank",
 "battle_kill_10512_1": "Voice_Default_S6_3.bank",
 "battle_kill_10513_1": "Voice_Default_S6_4.bank",
 "battle_kill_10514_1": "Voice_Default_S7_3.bank",
 "battle_kill_10515_1": "Voice_Default_S7_4.bank",
 "battle_kill_10601_1": "Voice_Default_0.bank",
 "battle_kill_10602_1": "Voice_Default_0.bank",
 "battle_kill_10603_1": "Voice_Default_0.bank",
 "battle_kill_10604_1": "Voice_Default_0.bank",
 "battle_kill_10605_1": "Voice_Default_S2_4.bank",
 "battle_kill_10606_1": "Voice_Default_S2_4.bank",
 "battle_kill_10607_1": "Voice_Default_S2_4.bank",
 "battle_kill_10608_1": "Voice_Default_S3_4.bank",
 "battle_kill_10609_1": "Voice_Default_S4_4.bank",
 "battle_kill_10610_1": "Voice_Default_S5_2.bank",
 "battle_kill_10611_1": "Voice_Default_S5_4.bank",
 "battle_kill_10612_1": "Voice_Default_S5_4.bank",
 "battle_kill_10613_1": "Voice_Default_S6_4.bank",
 "battle_kill_10614_1": "Voice_Default_S7_3.bank",
 "battle_kill_10615_1": "Voice_Default_S7_4.bank",
 "battle_kill_10616_1": "Voice_Default_S7_4.bank",
 "battle_kill_10617_1": "Voice_Default_S8_3.bank",
 "battle_kill_10702_1": "Voice_Default_0.bank",
 "battle_kill_10703_1": "Voice_Default_0.bank",
 "battle_kill_10704_1": "Voice_Default_0.bank",
 "battle_kill_10705_1": "Voice_Default_S2_2.bank",
 "battle_kill_10706_1": "Voice_Default_S2_4.bank",
 "battle_kill_10707_1": "Voice_Default_S3_3.bank",
 "battle_kill_10708_1": "Voice_Default_S3_4.bank",
 "battle_kill_10709_1": "Voice_Default_S4_4.bank",
 "battle_kill_10710_2": "Voice_Default_S4_4.bank",
 "battle_kill_10710_3": "Voice_Default_S4_4.bank",
 "battle_kill_10711_1": "Voice_Default_S5_4.bank",
 "battle_kill_10712_1": "Voice_Default_S5_4.bank",
 "battle_kill_10713_1": "Voice_Default_S6_4.bank",
 "battle_kill_10714_1": "Voice_Default_S6_4.bank",
 "battle_kill_10715_1": "Voice_Default_S7_4.bank",
 "battle_kill_10716_1": "Voice_Default_S7_4.bank",
 "battle_kill_10717_1": "Voice_Default_S8_3.bank",
 "battle_kill_10801_1": "Voice_Default_0.bank",
 "battle_kill_10802_1": "Voice_Default_0.bank",
 "battle_kill_10803_1": "Voice_Default_0.bank",
 "battle_kill_10804_1": "Voice_Default_0.bank",
 "battle_kill_10805_1": "Voice_Default_S2_3.bank",
 "battle_kill_10806_1": "Voice_Default_S2_4.bank",
 "battle_kill_10807_1": "Voice_Default_S2_4.bank",
 "battle_kill_10808_1": "Voice_Default_S3_4.bank",
 "battle_kill_10809_1": "Voice_Default_S4_3.bank",
 "battle_kill_10810_1": "Voice_Default_S4_4.bank",
 "battle_kill_10811_1": "Voice_Default_S5_4.bank",
 "battle_kill_10812_1": "Voice_Default_S6_3.bank",
 "battle_kill_10813_1": "Voice_Default_S6_4.bank",
 "battle_kill_10814_1": "Voice_Default_S7_3.bank",
 "battle_kill_10815_1": "Voice_Default_S7_4.bank",
 "battle_kill_10816_1": "Voice_Default_S8_1.bank",
 "battle_kill_10901_1": "Voice_Default_0.bank",
 "battle_kill_10902_1": "Voice_Default_0.bank",
 "battle_kill_10903_1": "Voice_Default_0.bank",
 "battle_kill_10904_1": "Voice_Default_0.bank",
 "battle_kill_10905_1": "Voice_Default_S2_1.bank",
 "battle_kill_10906_1": "Voice_Default_S2_4.bank",
 "battle_kill_10907_1": "Voice_Default_S2_4.bank",
 "battle_kill_10908_1": "Voice_Default_S3_4.bank",
 "battle_kill_10909_1": "Voice_Default_S4_4.bank",
 "battle_kill_10910_1": "Voice_Default_S4_4.bank",
 "battle_kill_10911_1": "Voice_Default_S5_3.bank",
 "battle_kill_10912_1": "Voice_Default_S6_1.bank",
 "battle_kill_10913_1": "Voice_Default_S6_3.bank",
 "battle_kill_10914_1": "Voice_Default_S6_4.bank",
 "battle_kill_10916_1": "Voice_Default_S7_4.bank",
 "battle_kill_10917_1": "Voice_Default_S8_2.bank",
 "battle_kill_11001_1": "Voice_Default_0.bank",
 "battle_kill_11002_1": "Voice_Default_0.bank",
 "battle_kill_11003_1": "Voice_Default_0.bank",
 "battle_kill_11004_1": "Voice_Default_0.bank",
 "battle_kill_11005_1": "Voice_Default_0.bank",
 "battle_kill_11006_1": "Voice_Default_S2_4.bank",
 "battle_kill_11007_1": "Voice_Default_S2_4.bank",
 "battle_kill_11008_1": "Voice_Default_S3_3.bank",
 "battle_kill_11010_1": "Voice_Default_S5_1.bank",
 "battle_kill_11011_1": "Voice_Default_S5_3.bank",
 "battle_kill_11012_1": "Voice_Default_S5_4.bank",
 "battle_kill_11013_1": "Voice_Default_S6_3.bank",
 "battle_kill_11014_1": "Voice_Default_S6_4.bank",
 "battle_kill_11015_1": "Voice_Default_S7_3.bank",
 "battle_kill_11017_1": "Voice_Default_S8_3.bank",
 "battle_kill_11101_1": "Voice_Default_0.bank",
 "battle_kill_11102_1": "Voice_Default_0.bank",
 "battle_kill_11103_1": "Voice_Default_0.bank",
 "battle_kill_11104_1": "Voice_Default_0.bank",
 "battle_kill_11105_1": "Voice_Default_S2_4.bank",
 "battle_kill_11106_1": "Voice_Default_S3_3.bank",
 "battle_kill_11107_1": "Voice_Default_S3_4.bank",
 "battle_kill_11108_1": "Voice_Default_S4_1.bank",
 "battle_kill_11109_1": "Voice_Default_S4_3.bank",
 "battle_kill_11110_1": "Voice_Default_S4_4.bank",
 "battle_kill_11111_1": "Voice_Default_S5_2.bank",
 "battle_kill_11112_1": "Voice_Default_S5_4.bank",
 "battle_kill_11113_1": "Voice_Default_S6_4.bank",
 "battle_kill_11114_1": "Voice_Default_S7_1.bank",
 "battle_kill_11115_1": "Voice_Default_S7_4.bank",
 "battle_kill_11116_1": "Voice_Default_S8_3.bank",
 "battle_kill_11201_1": "Voice_Default_0.bank",
 "battle_kill_11202_1": "Voice_Default_0.bank",
 "battle_kill_11203_1": "Voice_Default_0.bank",
 "battle_kill_11204_1": "Voice_Default_0.bank",
 "battle_kill_11205_1": "Voice_Default_S2_2.bank",
 "battle_kill_11206_1": "Voice_Default_S2_4.bank",
 "battle_kill_11207_1": "Voice_Default_S3_1.bank",
 "battle_kill_11208_1": "Voice_Default_S3_4.bank",
 "battle_kill_11209_1": "Voice_Default_S4_2.bank",
 "battle_kill_11210_1": "Voice_Default_S5_3.bank",
 "battle_kill_11211_1": "Voice_Default_S5_4.bank",
 "battle_kill_11212_1": "Voice_Default_S6_1.bank",
 "battle_kill_11213_1": "Voice_Default_S6_4.bank",
 "battle_kill_11214_1": "Voice_Default_S7_3.bank",
 "battle_kill_11215_1": "Voice_Default_S7_3.bank",
 "battle_kill_11216_1": "Voice_Default_S7_4.bank",
 "battle_kill_11217_1": "Voice_Default_S8_3.bank",
 "battle_kill_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battle_select_10101_1": "Voice_Default_0.bank",
 "battle_select_10102_1": "Voice_Default_0.bank",
 "battle_select_10103_1": "Voice_Default_0.bank",
 "battle_select_10104_1": "Voice_Default_S2_3.bank",
 "battle_select_10105_1": "Voice_Default_S2_4.bank",
 "battle_select_10106_1": "Voice_Default_S2_4.bank",
 "battle_select_10107_1": "Voice_Default_S3_3.bank",
 "battle_select_10108_1": "Voice_Default_S3_4.bank",
 "battle_select_10109_1": "Voice_Default_S4_3.bank",
 "battle_select_10110_1": "Voice_Default_S4_4.bank",
 "battle_select_10111_1": "Voice_Default_S5_4.bank",
 "battle_select_10112_1": "Voice_Default_S5_4.bank",
 "battle_select_10113_1": "Voice_Default_S6_3.bank",
 "battle_select_10114_1": "Voice_Default_S6_4.bank",
 "battle_select_10115_1": "Voice_Default_S7_3.bank",
 "battle_select_10116_1": "Voice_Default_S7_4.bank",
 "battle_select_10117_1": "Voice_Default_S8_3.bank",
 "battle_select_10201_1": "Voice_Default_0.bank",
 "battle_select_10202_1": "Voice_Default_0.bank",
 "battle_select_10203_1": "Voice_Default_0.bank",
 "battle_select_10204_1": "Voice_Default_0.bank",
 "battle_select_10205_1": "Voice_Default_S2_4.bank",
 "battle_select_10206_1": "Voice_Default_S2_4.bank",
 "battle_select_10207_1": "Voice_Default_S2_4.bank",
 "battle_select_10208_1": "Voice_Default_S3_4.bank",
 "battle_select_10209_1": "Voice_Default_S4_2.bank",
 "battle_select_10210_1": "Voice_Default_S4_4.bank",
 "battle_select_10211_1": "Voice_Default_S5_4.bank",
 "battle_select_10212_1": "Voice_Default_S6_2.bank",
 "battle_select_10213_1": "Voice_Default_S6_4.bank",
 "battle_select_10213_2": "Voice_Default_S6_4.bank",
 "battle_select_10214_1": "Voice_Default_S7_1.bank",
 "battle_select_10216_1": "Voice_Default_S7_4.bank",
 "battle_select_10301_1": "Voice_Default_0.bank",
 "battle_select_10302_1": "Voice_Default_0.bank",
 "battle_select_10303_1": "Voice_Default_0.bank",
 "battle_select_10304_1": "Voice_Default_0.bank",
 "battle_select_10305_1": "Voice_Default_S2_4.bank",
 "battle_select_10306_1": "Voice_Default_S3_2.bank",
 "battle_select_10307_1": "Voice_Default_S3_4.bank",
 "battle_select_10308_1": "Voice_Default_S3_4.bank",
 "battle_select_10309_1": "Voice_Default_S4_4.bank",
 "battle_select_10310_1": "Voice_Default_S5_3.bank",
 "battle_select_10311_1": "Voice_Default_S5_4.bank",
 "battle_select_10312_1": "Voice_Default_S6_3.bank",
 "battle_select_10313_1": "Voice_Default_S6_4.bank",
 "battle_select_10315_1": "Voice_Default_S8_3.bank",
 "battle_select_10316_1": "Voice_Default_S8_3.bank",
 "battle_select_10402_1": "Voice_Default_0.bank",
 "battle_select_10403_1": "Voice_Default_0.bank",
 "battle_select_10404_1": "Voice_Default_0.bank",
 "battle_select_10405_1": "Voice_Default_S2_4.bank",
 "battle_select_10406_1": "Voice_Default_S3_1.bank",
 "battle_select_10407_1": "Voice_Default_S3_4.bank",
 "battle_select_10408_1": "Voice_Default_S4_3.bank",
 "battle_select_10409_1": "Voice_Default_S4_4.bank",
 "battle_select_10410_1": "Voice_Default_S4_4.bank",
 "battle_select_10411_1": "Voice_Default_S5_4.bank",
 "battle_select_10412_1": "Voice_Default_S6_4.bank",
 "battle_select_10413_1": "Voice_Default_S6_4.bank",
 "battle_select_10414_1": "Voice_Default_S7_3.bank",
 "battle_select_10415_1": "Voice_Default_S7_4.bank",
 "battle_select_10416_1": "Voice_Default_S8_1.bank",
 "battle_select_10501_1": "Voice_Default_0.bank",
 "battle_select_10502_1": "Voice_Default_0.bank",
 "battle_select_10503_1": "Voice_Default_0.bank",
 "battle_select_10504_1": "Voice_Default_0.bank",
 "battle_select_10505_1": "Voice_Default_S2_1.bank",
 "battle_select_10506_1": "Voice_Default_S2_4.bank",
 "battle_select_10507_1": "Voice_Default_S3_2.bank",
 "battle_select_10508_1": "Voice_Default_S3_4.bank",
 "battle_select_10509_1": "Voice_Default_S4_1.bank",
 "battle_select_10510_1": "Voice_Default_S4_4.bank",
 "battle_select_10511_1": "Voice_Default_S5_1.bank",
 "battle_select_10512_1": "Voice_Default_S6_3.bank",
 "battle_select_10513_1": "Voice_Default_S6_4.bank",
 "battle_select_10514_1": "Voice_Default_S7_3.bank",
 "battle_select_10515_1": "Voice_Default_S7_4.bank",
 "battle_select_10601_1": "Voice_Default_0.bank",
 "battle_select_10602_1": "Voice_Default_0.bank",
 "battle_select_10603_1": "Voice_Default_0.bank",
 "battle_select_10604_1": "Voice_Default_0.bank",
 "battle_select_10605_1": "Voice_Default_S2_4.bank",
 "battle_select_10606_1": "Voice_Default_S2_4.bank",
 "battle_select_10607_1": "Voice_Default_S2_4.bank",
 "battle_select_10608_1": "Voice_Default_S3_4.bank",
 "battle_select_10609_1": "Voice_Default_S4_4.bank",
 "battle_select_10610_1": "Voice_Default_S5_2.bank",
 "battle_select_10611_1": "Voice_Default_S5_4.bank",
 "battle_select_10612_1": "Voice_Default_S5_4.bank",
 "battle_select_10613_1": "Voice_Default_S6_4.bank",
 "battle_select_10614_1": "Voice_Default_S7_3.bank",
 "battle_select_10615_1": "Voice_Default_S7_4.bank",
 "battle_select_10616_1": "Voice_Default_S7_4.bank",
 "battle_select_10617_1": "Voice_Default_S8_3.bank",
 "battle_select_10702_1": "Voice_Default_0.bank",
 "battle_select_10703_1": "Voice_Default_0.bank",
 "battle_select_10704_1": "Voice_Default_0.bank",
 "battle_select_10705_1": "Voice_Default_S2_2.bank",
 "battle_select_10706_1": "Voice_Default_S2_4.bank",
 "battle_select_10707_1": "Voice_Default_S3_3.bank",
 "battle_select_10708_1": "Voice_Default_S3_4.bank",
 "battle_select_10709_1": "Voice_Default_S4_4.bank",
 "battle_select_10711_1": "Voice_Default_S5_4.bank",
 "battle_select_10712_1": "Voice_Default_S5_4.bank",
 "battle_select_10713_1": "Voice_Default_S6_4.bank",
 "battle_select_10714_1": "Voice_Default_S6_4.bank",
 "battle_select_10715_1": "Voice_Default_S7_4.bank",
 "battle_select_10716_1": "Voice_Default_S7_4.bank",
 "battle_select_10717_1": "Voice_Default_S8_3.bank",
 "battle_select_10801_1": "Voice_Default_0.bank",
 "battle_select_10802_1": "Voice_Default_0.bank",
 "battle_select_10803_1": "Voice_Default_0.bank",
 "battle_select_10804_1": "Voice_Default_0.bank",
 "battle_select_10805_1": "Voice_Default_S2_3.bank",
 "battle_select_10806_1": "Voice_Default_S2_4.bank",
 "battle_select_10807_1": "Voice_Default_S2_4.bank",
 "battle_select_10808_1": "Voice_Default_S3_4.bank",
 "battle_select_10809_1": "Voice_Default_S4_3.bank",
 "battle_select_10810_1": "Voice_Default_S4_4.bank",
 "battle_select_10811_1": "Voice_Default_S5_4.bank",
 "battle_select_10812_1": "Voice_Default_S6_3.bank",
 "battle_select_10813_1": "Voice_Default_S6_4.bank",
 "battle_select_10814_1": "Voice_Default_S7_3.bank",
 "battle_select_10815_1": "Voice_Default_S7_4.bank",
 "battle_select_10816_1": "Voice_Default_S8_1.bank",
 "battle_select_10901_1": "Voice_Default_0.bank",
 "battle_select_10902_1": "Voice_Default_0.bank",
 "battle_select_10903_1": "Voice_Default_0.bank",
 "battle_select_10904_1": "Voice_Default_0.bank",
 "battle_select_10905_1": "Voice_Default_S2_1.bank",
 "battle_select_10906_1": "Voice_Default_S2_4.bank",
 "battle_select_10907_1": "Voice_Default_S2_4.bank",
 "battle_select_10908_1": "Voice_Default_S3_4.bank",
 "battle_select_10909_1": "Voice_Default_S4_4.bank",
 "battle_select_10910_1": "Voice_Default_S4_4.bank",
 "battle_select_10911_1": "Voice_Default_S5_3.bank",
 "battle_select_10912_1": "Voice_Default_S6_1.bank",
 "battle_select_10913_1": "Voice_Default_S6_3.bank",
 "battle_select_10914_1": "Voice_Default_S6_4.bank",
 "battle_select_10916_1": "Voice_Default_S7_4.bank",
 "battle_select_10917_1": "Voice_Default_S8_2.bank",
 "battle_select_11001_1": "Voice_Default_0.bank",
 "battle_select_11002_1": "Voice_Default_0.bank",
 "battle_select_11003_1": "Voice_Default_0.bank",
 "battle_select_11004_1": "Voice_Default_0.bank",
 "battle_select_11005_1": "Voice_Default_0.bank",
 "battle_select_11006_1": "Voice_Default_S2_4.bank",
 "battle_select_11007_1": "Voice_Default_S2_4.bank",
 "battle_select_11008_1": "Voice_Default_S3_3.bank",
 "battle_select_11010_1": "Voice_Default_S5_1.bank",
 "battle_select_11011_1": "Voice_Default_S5_3.bank",
 "battle_select_11012_1": "Voice_Default_S5_4.bank",
 "battle_select_11013_1": "Voice_Default_S6_3.bank",
 "battle_select_11014_1": "Voice_Default_S6_4.bank",
 "battle_select_11015_1": "Voice_Default_S7_3.bank",
 "battle_select_11017_1": "Voice_Default_S8_3.bank",
 "battle_select_11101_1": "Voice_Default_0.bank",
 "battle_select_11102_1": "Voice_Default_0.bank",
 "battle_select_11103_1": "Voice_Default_0.bank",
 "battle_select_11104_1": "Voice_Default_0.bank",
 "battle_select_11105_1": "Voice_Default_S2_4.bank",
 "battle_select_11106_1": "Voice_Default_S3_3.bank",
 "battle_select_11107_1": "Voice_Default_S3_4.bank",
 "battle_select_11108_1": "Voice_Default_S4_1.bank",
 "battle_select_11109_1": "Voice_Default_S4_3.bank",
 "battle_select_11110_1": "Voice_Default_S4_4.bank",
 "battle_select_11111_1": "Voice_Default_S5_2.bank",
 "battle_select_11112_1": "Voice_Default_S5_4.bank",
 "battle_select_11113_1": "Voice_Default_S6_4.bank",
 "battle_select_11114_1": "Voice_Default_S7_1.bank",
 "battle_select_11115_1": "Voice_Default_S7_4.bank",
 "battle_select_11116_1": "Voice_Default_S8_3.bank",
 "battle_select_11201_1": "Voice_Default_0.bank",
 "battle_select_11202_1": "Voice_Default_0.bank",
 "battle_select_11203_1": "Voice_Default_0.bank",
 "battle_select_11204_1": "Voice_Default_0.bank",
 "battle_select_11205_1": "Voice_Default_S2_2.bank",
 "battle_select_11206_1": "Voice_Default_S2_4.bank",
 "battle_select_11207_1": "Voice_Default_S3_1.bank",
 "battle_select_11208_1": "Voice_Default_S3_4.bank",
 "battle_select_11209_1": "Voice_Default_S4_2.bank",
 "battle_select_11210_1": "Voice_Default_S5_3.bank",
 "battle_select_11211_1": "Voice_Default_S5_4.bank",
 "battle_select_11212_1": "Voice_Default_S6_1.bank",
 "battle_select_11213_1": "Voice_Default_S6_4.bank",
 "battle_select_11214_1": "Voice_Default_S7_3.bank",
 "battle_select_11215_1": "Voice_Default_S7_3.bank",
 "battle_select_11216_1": "Voice_Default_S7_4.bank",
 "battle_select_11217_1": "Voice_Default_S8_3.bank",
 "battle_select_hysteric_10312_1": "Voice_Default_S6_3.bank",
 "battleentry_10101_1": "Voice_Default_0.bank",
 "battleentry_10102_1": "Voice_Default_0.bank",
 "battleentry_10103_1": "Voice_Default_0.bank",
 "battleentry_10104_1": "Voice_Default_S2_3.bank",
 "battleentry_10105_1": "Voice_Default_S2_4.bank",
 "battleentry_10106_1": "Voice_Default_S2_4.bank",
 "battleentry_10107_1": "Voice_Default_S3_3.bank",
 "battleentry_10108_1": "Voice_Default_S3_4.bank",
 "battleentry_10109_1": "Voice_Default_S4_3.bank",
 "battleentry_10110_1": "Voice_Default_S4_4.bank",
 "battleentry_10111_1": "Voice_Default_S5_4.bank",
 "battleentry_10112_1": "Voice_Default_S5_4.bank",
 "battleentry_10113_1": "Voice_Default_S6_3.bank",
 "battleentry_10114_1": "Voice_Default_S6_4.bank",
 "battleentry_10115_1": "Voice_Default_S7_3.bank",
 "battleentry_10116_1": "Voice_Default_S7_4.bank",
 "battleentry_10117_1": "Voice_Default_S8_3.bank",
 "battleentry_10201_1": "Voice_Default_0.bank",
 "battleentry_10202_1": "Voice_Default_0.bank",
 "battleentry_10203_1": "Voice_Default_0.bank",
 "battleentry_10204_1": "Voice_Default_0.bank",
 "battleentry_10205_1": "Voice_Default_S2_4.bank",
 "battleentry_10206_1": "Voice_Default_S2_4.bank",
 "battleentry_10207_1": "Voice_Default_S2_4.bank",
 "battleentry_10208_1": "Voice_Default_S3_4.bank",
 "battleentry_10209_1": "Voice_Default_S4_2.bank",
 "battleentry_10210_1": "Voice_Default_S4_4.bank",
 "battleentry_10211_1": "Voice_Default_S5_4.bank",
 "battleentry_10212_1": "Voice_Default_S6_2.bank",
 "battleentry_10213_1": "Voice_Default_S6_4.bank",
 "battleentry_10214_1": "Voice_Default_S7_1.bank",
 "battleentry_10215_1": "Voice_Default_S7_3.bank",
 "battleentry_10216_1": "Voice_Default_S7_4.bank",
 "battleentry_10301_1": "Voice_Default_0.bank",
 "battleentry_10302_1": "Voice_Default_0.bank",
 "battleentry_10303_1": "Voice_Default_0.bank",
 "battleentry_10304_1": "Voice_Default_0.bank",
 "battleentry_10305_1": "Voice_Default_S2_4.bank",
 "battleentry_10306_1": "Voice_Default_S3_2.bank",
 "battleentry_10307_1": "Voice_Default_S3_4.bank",
 "battleentry_10308_1": "Voice_Default_S3_4.bank",
 "battleentry_10309_1": "Voice_Default_S4_4.bank",
 "battleentry_10310_1": "Voice_Default_S5_3.bank",
 "battleentry_10311_1": "Voice_Default_S5_4.bank",
 "battleentry_10312_1": "Voice_Default_S6_3.bank",
 "battleentry_10313_1": "Voice_Default_S6_4.bank",
 "battleentry_10314_1": "Voice_Default_S7_2.bank",
 "battleentry_10315_1": "Voice_Default_S8_3.bank",
 "battleentry_10316_1": "Voice_Default_S8_3.bank",
 "battleentry_10401_1": "Voice_Default_0.bank",
 "battleentry_10402_1": "Voice_Default_0.bank",
 "battleentry_10403_1": "Voice_Default_0.bank",
 "battleentry_10404_1": "Voice_Default_0.bank",
 "battleentry_10405_1": "Voice_Default_S2_4.bank",
 "battleentry_10406_1": "Voice_Default_S3_1.bank",
 "battleentry_10407_1": "Voice_Default_S3_4.bank",
 "battleentry_10408_1": "Voice_Default_S4_3.bank",
 "battleentry_10409_1": "Voice_Default_S4_4.bank",
 "battleentry_10410_1": "Voice_Default_S4_4.bank",
 "battleentry_10410_2": "Voice_Default_S4_4.bank",
 "battleentry_10411_1": "Voice_Default_S5_4.bank",
 "battleentry_10412_1": "Voice_Default_S6_4.bank",
 "battleentry_10413_1": "Voice_Default_S6_4.bank",
 "battleentry_10414_1": "Voice_Default_S7_3.bank",
 "battleentry_10415_1": "Voice_Default_S7_4.bank",
 "battleentry_10416_1": "Voice_Default_S8_1.bank",
 "battleentry_10501_1": "Voice_Default_0.bank",
 "battleentry_10502_1": "Voice_Default_0.bank",
 "battleentry_10503_1": "Voice_Default_0.bank",
 "battleentry_10504_1": "Voice_Default_0.bank",
 "battleentry_10505_1": "Voice_Default_S2_1.bank",
 "battleentry_10506_1": "Voice_Default_S2_4.bank",
 "battleentry_10507_1": "Voice_Default_S3_2.bank",
 "battleentry_10508_1": "Voice_Default_S3_4.bank",
 "battleentry_10509_1": "Voice_Default_S4_1.bank",
 "battleentry_10510_1": "Voice_Default_S4_4.bank",
 "battleentry_10511_1": "Voice_Default_S5_1.bank",
 "battleentry_10512_1": "Voice_Default_S6_3.bank",
 "battleentry_10513_1": "Voice_Default_S6_4.bank",
 "battleentry_10514_1": "Voice_Default_S7_3.bank",
 "battleentry_10515_1": "Voice_Default_S7_4.bank",
 "battleentry_10601_1": "Voice_Default_0.bank",
 "battleentry_10602_1": "Voice_Default_0.bank",
 "battleentry_10603_1": "Voice_Default_0.bank",
 "battleentry_10604_1": "Voice_Default_0.bank",
 "battleentry_10605_1": "Voice_Default_S2_4.bank",
 "battleentry_10606_1": "Voice_Default_S2_4.bank",
 "battleentry_10607_1": "Voice_Default_S2_4.bank",
 "battleentry_10608_1": "Voice_Default_S3_4.bank",
 "battleentry_10609_1": "Voice_Default_S4_4.bank",
 "battleentry_10610_1": "Voice_Default_S5_2.bank",
 "battleentry_10611_1": "Voice_Default_S5_4.bank",
 "battleentry_10612_1": "Voice_Default_S5_4.bank",
 "battleentry_10613_1": "Voice_Default_S6_4.bank",
 "battleentry_10614_1": "Voice_Default_S7_3.bank",
 "battleentry_10615_1": "Voice_Default_S7_4.bank",
 "battleentry_10616_1": "Voice_Default_S7_4.bank",
 "battleentry_10617_1": "Voice_Default_S8_3.bank",
 "battleentry_10701_1": "Voice_Default_0.bank",
 "battleentry_10702_1": "Voice_Default_0.bank",
 "battleentry_10703_1": "Voice_Default_0.bank",
 "battleentry_10704_1": "Voice_Default_0.bank",
 "battleentry_10705_1": "Voice_Default_S2_2.bank",
 "battleentry_10706_1": "Voice_Default_S2_4.bank",
 "battleentry_10707_1": "Voice_Default_S3_3.bank",
 "battleentry_10708_1": "Voice_Default_S3_4.bank",
 "battleentry_10709_1": "Voice_Default_S4_4.bank",
 "battleentry_10710_1": "Voice_Default_S4_4.bank",
 "battleentry_10711_1": "Voice_Default_S5_4.bank",
 "battleentry_10712_1": "Voice_Default_S5_4.bank",
 "battleentry_10713_1": "Voice_Default_S6_4.bank",
 "battleentry_10714_1": "Voice_Default_S6_4.bank",
 "battleentry_10715_1": "Voice_Default_S7_4.bank",
 "battleentry_10716_1": "Voice_Default_S7_4.bank",
 "battleentry_10717_1": "Voice_Default_S8_3.bank",
 "battleentry_10801_1": "Voice_Default_0.bank",
 "battleentry_10802_1": "Voice_Default_0.bank",
 "battleentry_10803_1": "Voice_Default_0.bank",
 "battleentry_10804_1": "Voice_Default_0.bank",
 "battleentry_10805_1": "Voice_Default_S2_3.bank",
 "battleentry_10806_1": "Voice_Default_S2_4.bank",
 "battleentry_10807_1": "Voice_Default_S2_4.bank",
 "battleentry_10808_1": "Voice_Default_S3_4.bank",
 "battleentry_10809_1": "Voice_Default_S4_3.bank",
 "battleentry_10810_1": "Voice_Default_S4_4.bank",
 "battleentry_10811_1": "Voice_Default_S5_4.bank",
 "battleentry_10812_1": "Voice_Default_S6_3.bank",
 "battleentry_10813_1": "Voice_Default_S6_4.bank",
 "battleentry_10814_1": "Voice_Default_S7_3.bank",
 "battleentry_10815_1": "Voice_Default_S7_4.bank",
 "battleentry_10816_1": "Voice_Default_S8_1.bank",
 "battleentry_10901_1": "Voice_Default_0.bank",
 "battleentry_10902_1": "Voice_Default_0.bank",
 "battleentry_10903_1": "Voice_Default_0.bank",
 "battleentry_10904_1": "Voice_Default_0.bank",
 "battleentry_10905_1": "Voice_Default_S2_1.bank",
 "battleentry_10906_1": "Voice_Default_S2_4.bank",
 "battleentry_10907_1": "Voice_Default_S2_4.bank",
 "battleentry_10908_1": "Voice_Default_S3_4.bank",
 "battleentry_10909_1": "Voice_Default_S4_4.bank",
 "battleentry_10910_1": "Voice_Default_S4_4.bank",
 "battleentry_10911_1": "Voice_Default_S5_3.bank",
 "battleentry_10912_1": "Voice_Default_S6_1.bank",
 "battleentry_10913_1": "Voice_Default_S6_3.bank",
 "battleentry_10914_1": "Voice_Default_S6_4.bank",
 "battleentry_10915_1": "Voice_Default_S7_4.bank",
 "battleentry_10916_1": "Voice_Default_S7_4.bank",
 "battleentry_10917_1": "Voice_Default_S8_2.bank",
 "battleentry_11001_1": "Voice_Default_0.bank",
 "battleentry_11002_1": "Voice_Default_0.bank",
 "battleentry_11003_1": "Voice_Default_0.bank",
 "battleentry_11004_1": "Voice_Default_0.bank",
 "battleentry_11005_1": "Voice_Default_0.bank",
 "battleentry_11006_1": "Voice_Default_S2_4.bank",
 "battleentry_11007_1": "Voice_Default_S2_4.bank",
 "battleentry_11008_1": "Voice_Default_S3_3.bank",
 "battleentry_11009_1": "Voice_Default_S4_3.bank",
 "battleentry_11010_1": "Voice_Default_S5_1.bank",
 "battleentry_11011_1": "Voice_Default_S5_3.bank",
 "battleentry_11012_1": "Voice_Default_S5_4.bank",
 "battleentry_11013_1": "Voice_Default_S6_3.bank",
 "battleentry_11014_1": "Voice_Default_S6_4.bank",
 "battleentry_11015_1": "Voice_Default_S7_3.bank",
 "battleentry_11016_1": "Voice_Default_S8_3.bank",
 "battleentry_11017_1": "Voice_Default_S8_3.bank",
 "battleentry_11101_1": "Voice_Default_0.bank",
 "battleentry_11102_1": "Voice_Default_0.bank",
 "battleentry_11103_1": "Voice_Default_0.bank",
 "battleentry_11104_1": "Voice_Default_0.bank",
 "battleentry_11105_1": "Voice_Default_S2_4.bank",
 "battleentry_11106_1": "Voice_Default_S3_3.bank",
 "battleentry_11107_1": "Voice_Default_S3_4.bank",
 "battleentry_11108_1": "Voice_Default_S4_1.bank",
 "battleentry_11109_1": "Voice_Default_S4_3.bank",
 "battleentry_11110_1": "Voice_Default_S4_4.bank",
 "battleentry_11111_1": "Voice_Default_S5_2.bank",
 "battleentry_11112_1": "Voice_Default_S5_4.bank",
 "battleentry_11113_1": "Voice_Default_S6_4.bank",
 "battleentry_11114_1": "Voice_Default_S7_1.bank",
 "battleentry_11115_1": "Voice_Default_S7_4.bank",
 "battleentry_11116_1": "Voice_Default_S8_3.bank",
 "battleentry_11201_1": "Voice_Default_0.bank",
 "battleentry_11202_1": "Voice_Default_0.bank",
 "battleentry_11203_1": "Voice_Default_0.bank",
 "battleentry_11204_1": "Voice_Default_0.bank",
 "battleentry_11205_1": "Voice_Default_S2_2.bank",
 "battleentry_11206_1": "Voice_Default_S2_4.bank",
 "battleentry_11207_1": "Voice_Default_S3_1.bank",
 "battleentry_11208_1": "Voice_Default_S3_4.bank",
 "battleentry_11209_1": "Voice_Default_S4_2.bank",
 "battleentry_11210_1": "Voice_Default_S5_3.bank",
 "battleentry_11211_1": "Voice_Default_S5_4.bank",
 "battleentry_11212_1": "Voice_Default_S6_1.bank",
 "battleentry_11213_1": "Voice_Default_S6_4.bank",
 "battleentry_11214_1": "Voice_Default_S7_3.bank",
 "battleentry_11215_1": "Voice_Default_S7_3.bank",
 "battleentry_11216_1": "Voice_Default_S7_4.bank",
 "battleentry_11217_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10101_1": "Voice_Default_0.bank",
 "choice_fail_n_10102_1": "Voice_Default_0.bank",
 "choice_fail_n_10103_1": "Voice_Default_0.bank",
 "choice_fail_n_10104_1": "Voice_Default_S2_3.bank",
 "choice_fail_n_10105_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10106_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10107_1": "Voice_Default_S3_3.bank",
 "choice_fail_n_10108_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10109_1": "Voice_Default_S4_3.bank",
 "choice_fail_n_10110_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10111_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10112_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10113_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_10114_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10115_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10116_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10117_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10201_1": "Voice_Default_0.bank",
 "choice_fail_n_10202_1": "Voice_Default_0.bank",
 "choice_fail_n_10203_1": "Voice_Default_0.bank",
 "choice_fail_n_10204_1": "Voice_Default_0.bank",
 "choice_fail_n_10205_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10206_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10207_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10208_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10209_1": "Voice_Default_S4_2.bank",
 "choice_fail_n_10210_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10211_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10212_1": "Voice_Default_S6_2.bank",
 "choice_fail_n_10213_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10214_1": "Voice_Default_S7_1.bank",
 "choice_fail_n_10215_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10216_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10301_1": "Voice_Default_0.bank",
 "choice_fail_n_10302_1": "Voice_Default_0.bank",
 "choice_fail_n_10303_1": "Voice_Default_0.bank",
 "choice_fail_n_10304_1": "Voice_Default_0.bank",
 "choice_fail_n_10305_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10306_1": "Voice_Default_S3_2.bank",
 "choice_fail_n_10307_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10308_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10309_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10310_1": "Voice_Default_S5_3.bank",
 "choice_fail_n_10311_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10312_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_10313_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10314_1": "Voice_Default_S7_2.bank",
 "choice_fail_n_10315_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10316_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10401_1": "Voice_Default_0.bank",
 "choice_fail_n_10402_1": "Voice_Default_0.bank",
 "choice_fail_n_10403_1": "Voice_Default_0.bank",
 "choice_fail_n_10404_1": "Voice_Default_0.bank",
 "choice_fail_n_10405_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10406_1": "Voice_Default_S3_1.bank",
 "choice_fail_n_10407_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10408_1": "Voice_Default_S4_3.bank",
 "choice_fail_n_10409_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10410_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10411_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10412_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10413_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10414_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10415_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10416_1": "Voice_Default_S8_1.bank",
 "choice_fail_n_10501_1": "Voice_Default_0.bank",
 "choice_fail_n_10502_1": "Voice_Default_0.bank",
 "choice_fail_n_10503_1": "Voice_Default_0.bank",
 "choice_fail_n_10504_1": "Voice_Default_0.bank",
 "choice_fail_n_10505_1": "Voice_Default_S2_1.bank",
 "choice_fail_n_10506_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10507_1": "Voice_Default_S3_2.bank",
 "choice_fail_n_10508_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10509_1": "Voice_Default_S4_1.bank",
 "choice_fail_n_10510_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10511_1": "Voice_Default_S5_1.bank",
 "choice_fail_n_10512_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_10513_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10514_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10515_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10601_1": "Voice_Default_0.bank",
 "choice_fail_n_10602_1": "Voice_Default_0.bank",
 "choice_fail_n_10603_1": "Voice_Default_0.bank",
 "choice_fail_n_10604_1": "Voice_Default_0.bank",
 "choice_fail_n_10605_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10606_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10607_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10608_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10609_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10610_1": "Voice_Default_S5_2.bank",
 "choice_fail_n_10611_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10612_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10613_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10614_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10615_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10616_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10617_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10701_1": "Voice_Default_0.bank",
 "choice_fail_n_10702_1": "Voice_Default_0.bank",
 "choice_fail_n_10703_1": "Voice_Default_0.bank",
 "choice_fail_n_10704_1": "Voice_Default_0.bank",
 "choice_fail_n_10705_1": "Voice_Default_S2_2.bank",
 "choice_fail_n_10706_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10707_1": "Voice_Default_S3_3.bank",
 "choice_fail_n_10708_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10709_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10710_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10711_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10712_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10713_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10714_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10715_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10716_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10717_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_10801_1": "Voice_Default_0.bank",
 "choice_fail_n_10802_1": "Voice_Default_0.bank",
 "choice_fail_n_10803_1": "Voice_Default_0.bank",
 "choice_fail_n_10804_1": "Voice_Default_0.bank",
 "choice_fail_n_10805_1": "Voice_Default_S2_3.bank",
 "choice_fail_n_10806_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10807_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10808_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10809_1": "Voice_Default_S4_3.bank",
 "choice_fail_n_10810_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10811_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_10812_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_10813_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10814_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_10815_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10816_1": "Voice_Default_S8_1.bank",
 "choice_fail_n_10901_1": "Voice_Default_0.bank",
 "choice_fail_n_10902_1": "Voice_Default_0.bank",
 "choice_fail_n_10903_1": "Voice_Default_0.bank",
 "choice_fail_n_10904_1": "Voice_Default_0.bank",
 "choice_fail_n_10905_1": "Voice_Default_S2_1.bank",
 "choice_fail_n_10906_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10907_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_10908_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_10909_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10910_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_10911_1": "Voice_Default_S5_3.bank",
 "choice_fail_n_10912_1": "Voice_Default_S6_1.bank",
 "choice_fail_n_10913_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_10914_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_10915_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10916_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_10917_1": "Voice_Default_S8_2.bank",
 "choice_fail_n_11001_1": "Voice_Default_0.bank",
 "choice_fail_n_11002_1": "Voice_Default_0.bank",
 "choice_fail_n_11003_1": "Voice_Default_0.bank",
 "choice_fail_n_11004_1": "Voice_Default_0.bank",
 "choice_fail_n_11005_1": "Voice_Default_0.bank",
 "choice_fail_n_11006_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_11007_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_11008_1": "Voice_Default_S3_3.bank",
 "choice_fail_n_11009_1": "Voice_Default_S4_3.bank",
 "choice_fail_n_11010_1": "Voice_Default_S5_1.bank",
 "choice_fail_n_11011_1": "Voice_Default_S5_3.bank",
 "choice_fail_n_11012_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_11013_1": "Voice_Default_S6_3.bank",
 "choice_fail_n_11014_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_11015_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_11016_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_11017_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_11101_1": "Voice_Default_0.bank",
 "choice_fail_n_11102_1": "Voice_Default_0.bank",
 "choice_fail_n_11103_1": "Voice_Default_0.bank",
 "choice_fail_n_11104_1": "Voice_Default_0.bank",
 "choice_fail_n_11105_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_11106_1": "Voice_Default_S3_3.bank",
 "choice_fail_n_11107_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_11108_1": "Voice_Default_S4_1.bank",
 "choice_fail_n_11109_1": "Voice_Default_S4_3.bank",
 "choice_fail_n_11110_1": "Voice_Default_S4_4.bank",
 "choice_fail_n_11111_1": "Voice_Default_S5_2.bank",
 "choice_fail_n_11112_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_11113_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_11114_1": "Voice_Default_S7_1.bank",
 "choice_fail_n_11115_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_11116_1": "Voice_Default_S8_3.bank",
 "choice_fail_n_11201_1": "Voice_Default_0.bank",
 "choice_fail_n_11202_1": "Voice_Default_0.bank",
 "choice_fail_n_11203_1": "Voice_Default_0.bank",
 "choice_fail_n_11204_1": "Voice_Default_0.bank",
 "choice_fail_n_11205_1": "Voice_Default_S2_2.bank",
 "choice_fail_n_11206_1": "Voice_Default_S2_4.bank",
 "choice_fail_n_11207_1": "Voice_Default_S3_1.bank",
 "choice_fail_n_11208_1": "Voice_Default_S3_4.bank",
 "choice_fail_n_11209_1": "Voice_Default_S4_2.bank",
 "choice_fail_n_11210_1": "Voice_Default_S5_3.bank",
 "choice_fail_n_11211_1": "Voice_Default_S5_4.bank",
 "choice_fail_n_11212_1": "Voice_Default_S6_1.bank",
 "choice_fail_n_11213_1": "Voice_Default_S6_4.bank",
 "choice_fail_n_11214_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_11215_1": "Voice_Default_S7_3.bank",
 "choice_fail_n_11216_1": "Voice_Default_S7_4.bank",
 "choice_fail_n_11217_1": "Voice_Default_S8_3.bank",
 "choice_success_p_10101_1": "Voice_Default_0.bank",
 "choice_success_p_10102_1": "Voice_Default_0.bank",
 "choice_success_p_10103_1": "Voice_Default_0.bank",
 "choice_success_p_10104_2": "Voice_Default_S2_3.bank",
 "choice_success_p_10105_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10106_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10107_2": "Voice_Default_S3_3.bank",
 "choice_success_p_10108_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10109_2": "Voice_Default_S4_3.bank",
 "choice_success_p_10110_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10111_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10112_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10113_2": "Voice_Default_S6_3.bank",
 "choice_success_p_10114_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10115_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10116_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10117_2": "Voice_Default_S8_3.bank",
 "choice_success_p_10201_1": "Voice_Default_0.bank",
 "choice_success_p_10202_1": "Voice_Default_0.bank",
 "choice_success_p_10203_1": "Voice_Default_0.bank",
 "choice_success_p_10204_2": "Voice_Default_0.bank",
 "choice_success_p_10205_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10206_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10207_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10208_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10209_2": "Voice_Default_S4_2.bank",
 "choice_success_p_10210_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10211_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10212_2": "Voice_Default_S6_2.bank",
 "choice_success_p_10213_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10214_2": "Voice_Default_S7_1.bank",
 "choice_success_p_10215_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10216_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10301_1": "Voice_Default_0.bank",
 "choice_success_p_10302_1": "Voice_Default_0.bank",
 "choice_success_p_10303_1": "Voice_Default_0.bank",
 "choice_success_p_10304_1": "Voice_Default_0.bank",
 "choice_success_p_10305_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10306_2": "Voice_Default_S3_2.bank",
 "choice_success_p_10307_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10308_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10309_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10310_2": "Voice_Default_S5_3.bank",
 "choice_success_p_10311_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10312_2": "Voice_Default_S6_3.bank",
 "choice_success_p_10313_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10314_2": "Voice_Default_S7_2.bank",
 "choice_success_p_10315_2": "Voice_Default_S8_3.bank",
 "choice_success_p_10316_2": "Voice_Default_S8_3.bank",
 "choice_success_p_10401_2": "Voice_Default_0.bank",
 "choice_success_p_10402_2": "Voice_Default_0.bank",
 "choice_success_p_10403_1": "Voice_Default_0.bank",
 "choice_success_p_10404_1": "Voice_Default_0.bank",
 "choice_success_p_10405_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10406_2": "Voice_Default_S3_1.bank",
 "choice_success_p_10407_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10408_2": "Voice_Default_S4_3.bank",
 "choice_success_p_10409_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10410_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10411_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10412_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10413_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10414_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10415_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10416_2": "Voice_Default_S8_1.bank",
 "choice_success_p_10501_2": "Voice_Default_0.bank",
 "choice_success_p_10502_2": "Voice_Default_0.bank",
 "choice_success_p_10503_2": "Voice_Default_0.bank",
 "choice_success_p_10504_2": "Voice_Default_0.bank",
 "choice_success_p_10505_2": "Voice_Default_S2_1.bank",
 "choice_success_p_10506_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10507_2": "Voice_Default_S3_2.bank",
 "choice_success_p_10508_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10509_2": "Voice_Default_S4_1.bank",
 "choice_success_p_10510_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10511_2": "Voice_Default_S5_1.bank",
 "choice_success_p_10512_2": "Voice_Default_S6_3.bank",
 "choice_success_p_10513_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10514_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10515_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10601_1": "Voice_Default_0.bank",
 "choice_success_p_10602_1": "Voice_Default_0.bank",
 "choice_success_p_10603_1": "Voice_Default_0.bank",
 "choice_success_p_10604_2": "Voice_Default_0.bank",
 "choice_success_p_10605_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10606_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10607_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10608_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10609_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10610_2": "Voice_Default_S5_2.bank",
 "choice_success_p_10611_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10612_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10613_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10614_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10615_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10616_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10617_2": "Voice_Default_S8_3.bank",
 "choice_success_p_10701_1": "Voice_Default_0.bank",
 "choice_success_p_10702_1": "Voice_Default_0.bank",
 "choice_success_p_10703_1": "Voice_Default_0.bank",
 "choice_success_p_10704_2": "Voice_Default_0.bank",
 "choice_success_p_10705_2": "Voice_Default_S2_2.bank",
 "choice_success_p_10706_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10707_2": "Voice_Default_S3_3.bank",
 "choice_success_p_10708_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10709_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10710_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10711_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10712_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10713_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10714_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10715_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10716_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10717_2": "Voice_Default_S8_3.bank",
 "choice_success_p_10801_1": "Voice_Default_0.bank",
 "choice_success_p_10802_1": "Voice_Default_0.bank",
 "choice_success_p_10803_1": "Voice_Default_0.bank",
 "choice_success_p_10804_1": "Voice_Default_0.bank",
 "choice_success_p_10805_2": "Voice_Default_S2_3.bank",
 "choice_success_p_10806_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10807_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10808_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10809_2": "Voice_Default_S4_3.bank",
 "choice_success_p_10810_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10811_2": "Voice_Default_S5_4.bank",
 "choice_success_p_10812_2": "Voice_Default_S6_3.bank",
 "choice_success_p_10813_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10814_2": "Voice_Default_S7_3.bank",
 "choice_success_p_10815_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10816_2": "Voice_Default_S8_1.bank",
 "choice_success_p_10901_1": "Voice_Default_0.bank",
 "choice_success_p_10902_1": "Voice_Default_0.bank",
 "choice_success_p_10903_1": "Voice_Default_0.bank",
 "choice_success_p_10904_2": "Voice_Default_0.bank",
 "choice_success_p_10905_1": "Voice_Default_S2_1.bank",
 "choice_success_p_10906_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10907_2": "Voice_Default_S2_4.bank",
 "choice_success_p_10908_2": "Voice_Default_S3_4.bank",
 "choice_success_p_10909_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10910_2": "Voice_Default_S4_4.bank",
 "choice_success_p_10911_2": "Voice_Default_S5_3.bank",
 "choice_success_p_10912_2": "Voice_Default_S6_1.bank",
 "choice_success_p_10913_2": "Voice_Default_S6_3.bank",
 "choice_success_p_10914_2": "Voice_Default_S6_4.bank",
 "choice_success_p_10915_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10916_2": "Voice_Default_S7_4.bank",
 "choice_success_p_10917_2": "Voice_Default_S8_2.bank",
 "choice_success_p_11001_1": "Voice_Default_0.bank",
 "choice_success_p_11002_1": "Voice_Default_0.bank",
 "choice_success_p_11003_1": "Voice_Default_0.bank",
 "choice_success_p_11004_1": "Voice_Default_0.bank",
 "choice_success_p_11005_1": "Voice_Default_0.bank",
 "choice_success_p_11006_2": "Voice_Default_S2_4.bank",
 "choice_success_p_11007_2": "Voice_Default_S2_4.bank",
 "choice_success_p_11008_2": "Voice_Default_S3_3.bank",
 "choice_success_p_11009_2": "Voice_Default_S4_3.bank",
 "choice_success_p_11010_2": "Voice_Default_S5_1.bank",
 "choice_success_p_11011_2": "Voice_Default_S5_3.bank",
 "choice_success_p_11012_2": "Voice_Default_S5_4.bank",
 "choice_success_p_11013_2": "Voice_Default_S6_3.bank",
 "choice_success_p_11014_2": "Voice_Default_S6_4.bank",
 "choice_success_p_11015_2": "Voice_Default_S7_3.bank",
 "choice_success_p_11016_2": "Voice_Default_S8_3.bank",
 "choice_success_p_11017_2": "Voice_Default_S8_3.bank",
 "choice_success_p_11101_1": "Voice_Default_0.bank",
 "choice_success_p_11102_1": "Voice_Default_0.bank",
 "choice_success_p_11103_2": "Voice_Default_0.bank",
 "choice_success_p_11104_2": "Voice_Default_0.bank",
 "choice_success_p_11105_2": "Voice_Default_S2_4.bank",
 "choice_success_p_11106_2": "Voice_Default_S3_3.bank",
 "choice_success_p_11107_2": "Voice_Default_S3_4.bank",
 "choice_success_p_11108_2": "Voice_Default_S4_1.bank",
 "choice_success_p_11109_2": "Voice_Default_S4_3.bank",
 "choice_success_p_11110_2": "Voice_Default_S4_4.bank",
 "choice_success_p_11111_2": "Voice_Default_S5_2.bank",
 "choice_success_p_11112_2": "Voice_Default_S5_4.bank",
 "choice_success_p_11113_2": "Voice_Default_S6_4.bank",
 "choice_success_p_11114_2": "Voice_Default_S7_1.bank",
 "choice_success_p_11115_2": "Voice_Default_S7_4.bank",
 "choice_success_p_11116_2": "Voice_Default_S8_3.bank",
 "choice_success_p_11201_1": "Voice_Default_0.bank",
 "choice_success_p_11202_1": "Voice_Default_0.bank",
 "choice_success_p_11203_1": "Voice_Default_0.bank",
 "choice_success_p_11204_1": "Voice_Default_0.bank",
 "choice_success_p_11205_1": "Voice_Default_S2_2.bank",
 "choice_success_p_11206_2": "Voice_Default_S2_4.bank",
 "choice_success_p_11207_2": "Voice_Default_S3_1.bank",
 "choice_success_p_11208_2": "Voice_Default_S3_4.bank",
 "choice_success_p_11209_2": "Voice_Default_S4_2.bank",
 "choice_success_p_11210_2": "Voice_Default_S5_3.bank",
 "choice_success_p_11211_2": "Voice_Default_S5_4.bank",
 "choice_success_p_11212_2": "Voice_Default_S6_1.bank",
 "choice_success_p_11213_2": "Voice_Default_S6_4.bank",
 "choice_success_p_11214_2": "Voice_Default_S7_3.bank",
 "choice_success_p_11215_2": "Voice_Default_S7_3.bank",
 "choice_success_p_11216_2": "Voice_Default_S7_4.bank",
 "choice_success_p_11217_2": "Voice_Default_S8_3.bank",
 "formation_10101_1": "Voice_Default_0.bank",
 "formation_10102_1": "Voice_Default_0.bank",
 "formation_10103_1": "Voice_Default_0.bank",
 "formation_10104_1": "Voice_Default_S2_3.bank",
 "formation_10105_1": "Voice_Default_S2_4.bank",
 "formation_10106_1": "Voice_Default_S2_4.bank",
 "formation_10107_1": "Voice_Default_S3_3.bank",
 "formation_10108_1": "Voice_Default_S3_4.bank",
 "formation_10109_1": "Voice_Default_S4_3.bank",
 "formation_10110_1": "Voice_Default_S4_4.bank",
 "formation_10111_1": "Voice_Default_S5_4.bank",
 "formation_10112_1": "Voice_Default_S5_4.bank",
 "formation_10113_1": "Voice_Default_S6_3.bank",
 "formation_10114_1": "Voice_Default_S6_4.bank",
 "formation_10115_1": "Voice_Default_S7_3.bank",
 "formation_10116_1": "Voice_Default_S7_4.bank",
 "formation_10117_1": "Voice_Default_S8_3.bank",
 "formation_10201_1": "Voice_Default_0.bank",
 "formation_10202_1": "Voice_Default_0.bank",
 "formation_10203_1": "Voice_Default_0.bank",
 "formation_10204_1": "Voice_Default_0.bank",
 "formation_10205_1": "Voice_Default_S2_4.bank",
 "formation_10206_1": "Voice_Default_S2_4.bank",
 "formation_10207_1": "Voice_Default_S2_4.bank",
 "formation_10208_1": "Voice_Default_S3_4.bank",
 "formation_10209_1": "Voice_Default_S4_2.bank",
 "formation_10210_1": "Voice_Default_S4_4.bank",
 "formation_10211_1": "Voice_Default_S5_4.bank",
 "formation_10212_1": "Voice_Default_S6_2.bank",
 "formation_10213_1": "Voice_Default_S6_4.bank",
 "formation_10214_1": "Voice_Default_S7_1.bank",
 "formation_10215_1": "Voice_Default_S7_3.bank",
 "formation_10216_1": "Voice_Default_S7_4.bank",
 "formation_10301_1": "Voice_Default_0.bank",
 "formation_10302_1": "Voice_Default_0.bank",
 "formation_10303_1": "Voice_Default_0.bank",
 "formation_10304_1": "Voice_Default_0.bank",
 "formation_10305_1": "Voice_Default_S2_4.bank",
 "formation_10306_1": "Voice_Default_S3_2.bank",
 "formation_10307_1": "Voice_Default_S3_4.bank",
 "formation_10308_1": "Voice_Default_S3_4.bank",
 "formation_10309_1": "Voice_Default_S4_4.bank",
 "formation_10310_1": "Voice_Default_S5_3.bank",
 "formation_10311_1": "Voice_Default_S5_4.bank",
 "formation_10312_1": "Voice_Default_S6_3.bank",
 "formation_10313_1": "Voice_Default_S6_4.bank",
 "formation_10314_1": "Voice_Default_S7_2.bank",
 "formation_10315_1": "Voice_Default_S8_3.bank",
 "formation_10316_1": "Voice_Default_S8_3.bank",
 "formation_10401_1": "Voice_Default_0.bank",
 "formation_10402_1": "Voice_Default_0.bank",
 "formation_10403_1": "Voice_Default_0.bank",
 "formation_10404_1": "Voice_Default_0.bank",
 "formation_10405_1": "Voice_Default_S2_4.bank",
 "formation_10406_1": "Voice_Default_S3_1.bank",
 "formation_10407_1": "Voice_Default_S3_4.bank",
 "formation_10408_1": "Voice_Default_S4_3.bank",
 "formation_10409_1": "Voice_Default_S4_4.bank",
 "formation_10410_1": "Voice_Default_S4_4.bank",
 "formation_10411_1": "Voice_Default_S5_4.bank",
 "formation_10412_1": "Voice_Default_S6_4.bank",
 "formation_10413_1": "Voice_Default_S6_4.bank",
 "formation_10414_1": "Voice_Default_S7_3.bank",
 "formation_10415_1": "Voice_Default_S7_4.bank",
 "formation_10416_1": "Voice_Default_S8_1.bank",
 "formation_10501_1": "Voice_Default_0.bank",
 "formation_10502_1": "Voice_Default_0.bank",
 "formation_10503_1": "Voice_Default_0.bank",
 "formation_10504_1": "Voice_Default_0.bank",
 "formation_10505_1": "Voice_Default_S2_1.bank",
 "formation_10506_1": "Voice_Default_S2_4.bank",
 "formation_10507_1": "Voice_Default_S3_2.bank",
 "formation_10508_1": "Voice_Default_S3_4.bank",
 "formation_10509_1": "Voice_Default_S4_1.bank",
 "formation_10510_1": "Voice_Default_S4_4.bank",
 "formation_10511_1": "Voice_Default_S5_1.bank",
 "formation_10512_1": "Voice_Default_S6_3.bank",
 "formation_10513_1": "Voice_Default_S6_4.bank",
 "formation_10514_1": "Voice_Default_S7_3.bank",
 "formation_10515_1": "Voice_Default_S7_4.bank",
 "formation_10601_1": "Voice_Default_0.bank",
 "formation_10602_1": "Voice_Default_0.bank",
 "formation_10603_1": "Voice_Default_0.bank",
 "formation_10604_1": "Voice_Default_0.bank",
 "formation_10605_1": "Voice_Default_S2_4.bank",
 "formation_10606_1": "Voice_Default_S2_4.bank",
 "formation_10607_1": "Voice_Default_S2_4.bank",
 "formation_10608_1": "Voice_Default_S3_4.bank",
 "formation_10609_1": "Voice_Default_S4_4.bank",
 "formation_10610_1": "Voice_Default_S5_2.bank",
 "formation_10611_1": "Voice_Default_S5_4.bank",
 "formation_10612_1": "Voice_Default_S5_4.bank",
 "formation_10613_1": "Voice_Default_S6_4.bank",
 "formation_10614_1": "Voice_Default_S7_3.bank",
 "formation_10615_1": "Voice_Default_S7_4.bank",
 "formation_10616_1": "Voice_Default_S7_4.bank",
 "formation_10617_1": "Voice_Default_S8_3.bank",
 "formation_10701_1": "Voice_Default_0.bank",
 "formation_10702_1": "Voice_Default_0.bank",
 "formation_10703_1": "Voice_Default_0.bank",
 "formation_10704_1": "Voice_Default_0.bank",
 "formation_10705_1": "Voice_Default_S2_2.bank",
 "formation_10706_1": "Voice_Default_S2_4.bank",
 "formation_10707_1": "Voice_Default_S3_3.bank",
 "formation_10708_1": "Voice_Default_S3_4.bank",
 "formation_10709_1": "Voice_Default_S4_4.bank",
 "formation_10710_1": "Voice_Default_S4_4.bank",
 "formation_10710_1_A": "Voice_Default_S4_4.bank",
 "formation_10711_1": "Voice_Default_S5_4.bank",
 "formation_10712_1": "Voice_Default_S5_4.bank",
 "formation_10713_1": "Voice_Default_S6_4.bank",
 "formation_10714_1": "Voice_Default_S6_4.bank",
 "formation_10715_1": "Voice_Default_S7_4.bank",
 "formation_10716_1": "Voice_Default_S7_4.bank",
 "formation_10717_1": "Voice_Default_S8_3.bank",
 "formation_10801_1": "Voice_Default_0.bank",
 "formation_10802_1": "Voice_Default_0.bank",
 "formation_10803_1": "Voice_Default_0.bank",
 "formation_10804_1": "Voice_Default_0.bank",
 "formation_10805_1": "Voice_Default_S2_3.bank",
 "formation_10806_1": "Voice_Default_S2_4.bank",
 "formation_10807_1": "Voice_Default_S2_4.bank",
 "formation_10808_1": "Voice_Default_S3_4.bank",
 "formation_10809_1": "Voice_Default_S4_3.bank",
 "formation_10810_1": "Voice_Default_S4_4.bank",
 "formation_10811_1": "Voice_Default_S5_4.bank",
 "formation_10812_1": "Voice_Default_S6_3.bank",
 "formation_10813_1": "Voice_Default_S6_4.bank",
 "formation_10814_1": "Voice_Default_S7_3.bank",
 "formation_10815_1": "Voice_Default_S7_4.bank",
 "formation_10816_1": "Voice_Default_S8_1.bank",
 "formation_10901_1": "Voice_Default_0.bank",
 "formation_10902_1": "Voice_Default_0.bank",
 "formation_10903_1": "Voice_Default_0.bank",
 "formation_10904_1": "Voice_Default_0.bank",
 "formation_10905_1": "Voice_Default_S2_1.bank",
 "formation_10906_1": "Voice_Default_S2_4.bank",
 "formation_10907_1": "Voice_Default_S2_4.bank",
 "formation_10908_1": "Voice_Default_S3_4.bank",
 "formation_10909_1": "Voice_Default_S4_4.bank",
 "formation_10910_1": "Voice_Default_S4_4.bank",
 "formation_10910_2": "Voice_Default_S4_4.bank",
 "formation_10911_1": "Voice_Default_S5_3.bank",
 "formation_10912_1": "Voice_Default_S6_1.bank",
 "formation_10913_1": "Voice_Default_S6_3.bank",
 "formation_10914_1": "Voice_Default_S6_4.bank",
 "formation_10915_1": "Voice_Default_S7_4.bank",
 "formation_10916_1": "Voice_Default_S7_4.bank",
 "formation_10917_1": "Voice_Default_S8_2.bank",
 "formation_11001_1": "Voice_Default_0.bank",
 "formation_11002_1": "Voice_Default_0.bank",
 "formation_11003_1": "Voice_Default_0.bank",
 "formation_11004_1": "Voice_Default_0.bank",
 "formation_11005_1": "Voice_Default_0.bank",
 "formation_11006_1": "Voice_Default_S2_4.bank",
 "formation_11007_1": "Voice_Default_S2_4.bank",
 "formation_11008_1": "Voice_Default_S3_3.bank",
 "formation_11009_1": "Voice_Default_S4_3.bank",
 "formation_11010_1": "Voice_Default_S5_1.bank",
 "formation_11011_1": "Voice_Default_S5_3.bank",
 "formation_11012_1": "Voice_Default_S5_4.bank",
 "formation_11013_1": "Voice_Default_S6_3.bank",
 "formation_11014_1": "Voice_Default_S6_4.bank",
 "formation_11015_1": "Voice_Default_S7_3.bank",
 "formation_11016_1": "Voice_Default_S8_3.bank",
 "formation_11017_1": "Voice_Default_S8_3.bank",
 "formation_11101_1": "Voice_Default_0.bank",
 "formation_11102_1": "Voice_Default_0.bank",
 "formation_11103_1": "Voice_Default_0.bank",
 "formation_11104_1": "Voice_Default_0.bank",
 "formation_11105_1": "Voice_Default_S2_4.bank",
 "formation_11106_1": "Voice_Default_S3_3.bank",
 "formation_11107_1": "Voice_Default_S3_4.bank",
 "formation_11108_1": "Voice_Default_S4_1.bank",
 "formation_11109_1": "Voice_Default_S4_3.bank",
 "formation_11110_1": "Voice_Default_S4_4.bank",
 "formation_11111_1": "Voice_Default_S5_2.bank",
 "formation_11112_1": "Voice_Default_S5_4.bank",
 "formation_11113_1": "Voice_Default_S6_4.bank",
 "formation_11114_1": "Voice_Default_S7_1.bank",
 "formation_11115_1": "Voice_Default_S7_4.bank",
 "formation_11116_1": "Voice_Default_S8_3.bank",
 "formation_11201_1": "Voice_Default_0.bank",
 "formation_11202_1": "Voice_Default_0.bank",
 "formation_11203_1": "Voice_Default_0.bank",
 "formation_11204_1": "Voice_Default_0.bank",
 "formation_11205_1": "Voice_Default_S2_2.bank",
 "formation_11206_1": "Voice_Default_S2_4.bank",
 "formation_11207_1": "Voice_Default_S3_1.bank",
 "formation_11208_1": "Voice_Default_S3_4.bank",
 "formation_11209_1": "Voice_Default_S4_2.bank",
 "formation_11210_1": "Voice_Default_S5_3.bank",
 "formation_11211_1": "Voice_Default_S5_4.bank",
 "formation_11212_1": "Voice_Default_S6_1.bank",
 "formation_11213_1": "Voice_Default_S6_4.bank",
 "formation_11214_1": "Voice_Default_S7_3.bank",
 "formation_11215_1": "Voice_Default_S7_3.bank",
 "formation_11217_1": "Voice_Default_S8_3.bank",
 "gacksung_10102_1": "Voice_Default_0.bank",
 "gacksung_10103_1": "Voice_Default_0.bank",
 "gacksung_10104_1": "Voice_Default_S2_3.bank",
 "gacksung_10105_1": "Voice_Default_S2_4.bank",
 "gacksung_10106_1": "Voice_Default_S2_4.bank",
 "gacksung_10107_1": "Voice_Default_S3_3.bank",
 "gacksung_10108_1": "Voice_Default_S3_4.bank",
 "gacksung_10109_1": "Voice_Default_S4_3.bank",
 "gacksung_10110_1": "Voice_Default_S4_4.bank",
 "gacksung_10111_1": "Voice_Default_S5_4.bank",
 "gacksung_10112_1": "Voice_Default_S5_4.bank",
 "gacksung_10113_1": "Voice_Default_S6_3.bank",
 "gacksung_10114_1": "Voice_Default_S6_4.bank",
 "gacksung_10115_1": "Voice_Default_S7_3.bank",
 "gacksung_10116_1": "Voice_Default_S7_4.bank",
 "gacksung_10117_1": "Voice_Default_S8_3.bank",
 "gacksung_10202_1": "Voice_Default_0.bank",
 "gacksung_10203_1": "Voice_Default_0.bank",
 "gacksung_10204_1": "Voice_Default_0.bank",
 "gacksung_10205_1": "Voice_Default_S2_4.bank",
 "gacksung_10206_1": "Voice_Default_S2_4.bank",
 "gacksung_10207_1": "Voice_Default_S2_4.bank",
 "gacksung_10208_1": "Voice_Default_S3_4.bank",
 "gacksung_10209_1": "Voice_Default_S4_2.bank",
 "gacksung_10210_1": "Voice_Default_S4_4.bank",
 "gacksung_10211_1": "Voice_Default_S5_4.bank",
 "gacksung_10212_1": "Voice_Default_S6_2.bank",
 "gacksung_10213_1": "Voice_Default_S6_4.bank",
 "gacksung_10214_1": "Voice_Default_S7_1.bank",
 "gacksung_10215_1": "Voice_Default_S7_3.bank",
 "gacksung_10216_1": "Voice_Default_S7_4.bank",
 "gacksung_10302_1": "Voice_Default_0.bank",
 "gacksung_10303_1": "Voice_Default_0.bank",
 "gacksung_10304_1": "Voice_Default_0.bank",
 "gacksung_10305_1": "Voice_Default_S2_4.bank",
 "gacksung_10306_1": "Voice_Default_S3_2.bank",
 "gacksung_10307_1": "Voice_Default_S3_4.bank",
 "gacksung_10308_1": "Voice_Default_S3_4.bank",
 "gacksung_10309_1": "Voice_Default_S4_4.bank",
 "gacksung_10310_1": "Voice_Default_S5_3.bank",
 "gacksung_10311_1": "Voice_Default_S5_4.bank",
 "gacksung_10312_1": "Voice_Default_S6_3.bank",
 "gacksung_10313_1": "Voice_Default_S6_4.bank",
 "gacksung_10314_1": "Voice_Default_S7_2.bank",
 "gacksung_10315_1": "Voice_Default_S8_3.bank",
 "gacksung_10316_1": "Voice_Default_S8_3.bank",
 "gacksung_10402_1": "Voice_Default_0.bank",
 "gacksung_10403_1": "Voice_Default_0.bank",
 "gacksung_10404_1": "Voice_Default_0.bank",
 "gacksung_10405_1": "Voice_Default_S2_4.bank",
 "gacksung_10406_1": "Voice_Default_S3_1.bank",
 "gacksung_10407_1": "Voice_Default_S3_4.bank",
 "gacksung_10408_1": "Voice_Default_S4_3.bank",
 "gacksung_10409_1": "Voice_Default_S4_4.bank",
 "gacksung_10410_1": "Voice_Default_S4_4.bank",
 "gacksung_10411_1": "Voice_Default_S5_4.bank",
 "gacksung_10412_1": "Voice_Default_S6_4.bank",
 "gacksung_10413_1": "Voice_Default_S6_4.bank",
 "gacksung_10414_1": "Voice_Default_S7_3.bank",
 "gacksung_10415_1": "Voice_Default_S7_4.bank",
 "gacksung_10416_1": "Voice_Default_S8_1.bank",
 "gacksung_10502_1": "Voice_Default_0.bank",
 "gacksung_10503_1": "Voice_Default_0.bank",
 "gacksung_10504_1": "Voice_Default_0.bank",
 "gacksung_10505_1": "Voice_Default_S2_1.bank",
 "gacksung_10506_1": "Voice_Default_S2_4.bank",
 "gacksung_10507_1": "Voice_Default_S3_2.bank",
 "gacksung_10508_1": "Voice_Default_S3_4.bank",
 "gacksung_10509_1": "Voice_Default_S4_1.bank",
 "gacksung_10510_1": "Voice_Default_S4_4.bank",
 "gacksung_10511_1": "Voice_Default_S5_1.bank",
 "gacksung_10512_1": "Voice_Default_S6_3.bank",
 "gacksung_10513_1": "Voice_Default_S6_4.bank",
 "gacksung_10514_1": "Voice_Default_S7_3.bank",
 "gacksung_10515_1": "Voice_Default_S7_4.bank",
 "gacksung_10602_1": "Voice_Default_0.bank",
 "gacksung_10603_1": "Voice_Default_0.bank",
 "gacksung_10604_1": "Voice_Default_0.bank",
 "gacksung_10605_1": "Voice_Default_S2_4.bank",
 "gacksung_10606_1": "Voice_Default_S2_4.bank",
 "gacksung_10607_1": "Voice_Default_S2_4.bank",
 "gacksung_10608_1": "Voice_Default_S3_4.bank",
 "gacksung_10609_1": "Voice_Default_S4_4.bank",
 "gacksung_10610_1": "Voice_Default_S5_2.bank",
 "gacksung_10611_1": "Voice_Default_S5_4.bank",
 "gacksung_10612_1": "Voice_Default_S5_4.bank",
 "gacksung_10613_1": "Voice_Default_S6_4.bank",
 "gacksung_10614_1": "Voice_Default_S7_3.bank",
 "gacksung_10615_1": "Voice_Default_S7_4.bank",
 "gacksung_10616_1": "Voice_Default_S7_4.bank",
 "gacksung_10617_1": "Voice_Default_S8_3.bank",
 "gacksung_10702_1": "Voice_Default_0.bank",
 "gacksung_10703_1": "Voice_Default_0.bank",
 "gacksung_10704_1": "Voice_Default_0.bank",
 "gacksung_10705_1": "Voice_Default_S2_2.bank",
 "gacksung_10706_1": "Voice_Default_S2_4.bank",
 "gacksung_10707_1": "Voice_Default_S3_3.bank",
 "gacksung_10708_1": "Voice_Default_S3_4.bank",
 "gacksung_10709_1": "Voice_Default_S4_4.bank",
 "gacksung_10710_1": "Voice_Default_S4_4.bank",
 "gacksung_10711_1": "Voice_Default_S5_4.bank",
 "gacksung_10712_1": "Voice_Default_S5_4.bank",
 "gacksung_10713_1": "Voice_Default_S6_4.bank",
 "gacksung_10714_1": "Voice_Default_S6_4.bank",
 "gacksung_10715_1": "Voice_Default_S7_4.bank",
 "gacksung_10716_1": "Voice_Default_S7_4.bank",
 "gacksung_10717_1": "Voice_Default_S8_3.bank",
 "gacksung_10802_1": "Voice_Default_0.bank",
 "gacksung_10803_1": "Voice_Default_0.bank",
 "gacksung_10804_1": "Voice_Default_0.bank",
 "gacksung_10805_1": "Voice_Default_S2_3.bank",
 "gacksung_10806_1": "Voice_Default_S2_4.bank",
 "gacksung_10807_1": "Voice_Default_S2_4.bank",
 "gacksung_10808_1": "Voice_Default_S3_4.bank",
 "gacksung_10809_1": "Voice_Default_S4_3.bank",
 "gacksung_10810_1": "Voice_Default_S4_4.bank",
 "gacksung_10811_1": "Voice_Default_S5_4.bank",
 "gacksung_10812_1": "Voice_Default_S6_3.bank",
 "gacksung_10813_1": "Voice_Default_S6_4.bank",
 "gacksung_10814_1": "Voice_Default_S7_3.bank",
 "gacksung_10815_1": "Voice_Default_S7_4.bank",
 "gacksung_10816_1": "Voice_Default_S8_1.bank",
 "gacksung_10902_1": "Voice_Default_0.bank",
 "gacksung_10903_1": "Voice_Default_0.bank",
 "gacksung_10904_1": "Voice_Default_0.bank",
 "gacksung_10905_1": "Voice_Default_S2_1.bank",
 "gacksung_10906_1": "Voice_Default_S2_4.bank",
 "gacksung_10907_1": "Voice_Default_S2_4.bank",
 "gacksung_10908_1": "Voice_Default_S3_4.bank",
 "gacksung_10909_1": "Voice_Default_S4_4.bank",
 "gacksung_10910_1": "Voice_Default_S4_4.bank",
 "gacksung_10911_1": "Voice_Default_S5_3.bank",
 "gacksung_10912_1": "Voice_Default_S6_1.bank",
 "gacksung_10913_1": "Voice_Default_S6_3.bank",
 "gacksung_10914_1": "Voice_Default_S6_4.bank",
 "gacksung_10915_1": "Voice_Default_S7_4.bank",
 "gacksung_10916_1": "Voice_Default_S7_4.bank",
 "gacksung_10917_1": "Voice_Default_S8_2.bank",
 "gacksung_11002_1": "Voice_Default_0.bank",
 "gacksung_11003_1": "Voice_Default_0.bank",
 "gacksung_11004_1": "Voice_Default_0.bank",
 "gacksung_11005_1": "Voice_Default_0.bank",
 "gacksung_11006_1": "Voice_Default_S2_4.bank",
 "gacksung_11007_1": "Voice_Default_S2_4.bank",
 "gacksung_11008_1": "Voice_Default_S3_3.bank",
 "gacksung_11009_1": "Voice_Default_S4_3.bank",
 "gacksung_11010_1": "Voice_Default_S5_1.bank",
 "gacksung_11011_1": "Voice_Default_S5_3.bank",
 "gacksung_11012_1": "Voice_Default_S5_4.bank",
 "gacksung_11013_1": "Voice_Default_S6_3.bank",
 "gacksung_11014_1": "Voice_Default_S6_4.bank",
 "gacksung_11015_1": "Voice_Default_S7_3.bank",
 "gacksung_11016_1": "Voice_Default_S8_3.bank",
 "gacksung_11017_1": "Voice_Default_S8_3.bank",
 "gacksung_11102_1": "Voice_Default_0.bank",
 "gacksung_11103_1": "Voice_Default_0.bank",
 "gacksung_11104_1": "Voice_Default_0.bank",
 "gacksung_11105_1": "Voice_Default_S2_4.bank",
 "gacksung_11106_1": "Voice_Default_S3_3.bank",
 "gacksung_11107_1": "Voice_Default_S3_4.bank",
 "gacksung_11108_1": "Voice_Default_S4_1.bank",
 "gacksung_11109_1": "Voice_Default_S4_3.bank",
 "gacksung_11110_1": "Voice_Default_S4_4.bank",
 "gacksung_11111_1": "Voice_Default_S5_2.bank",
 "gacksung_11112_1": "Voice_Default_S5_4.bank",
 "gacksung_11113_1": "Voice_Default_S6_4.bank",
 "gacksung_11114_1": "Voice_Default_S7_1.bank",
 "gacksung_11115_1": "Voice_Default_S7_4.bank",
 "gacksung_11116_1": "Voice_Default_S8_3.bank",
 "gacksung_11202_1": "Voice_Default_0.bank",
 "gacksung_11203_1": "Voice_Default_0.bank",
 "gacksung_11204_1": "Voice_Default_0.bank",
 "gacksung_11205_1": "Voice_Default_S2_2.bank",
 "gacksung_11206_1": "Voice_Default_S2_4.bank",
 "gacksung_11207_1": "Voice_Default_S3_1.bank",
 "gacksung_11208_1": "Voice_Default_S3_4.bank",
 "gacksung_11209_1": "Voice_Default_S4_2.bank",
 "gacksung_11210_1": "Voice_Default_S5_3.bank",
 "gacksung_11211_1": "Voice_Default_S5_4.bank",
 "gacksung_11212_1": "Voice_Default_S6_1.bank",
 "gacksung_11213_1": "Voice_Default_S6_4.bank",
 "gacksung_11214_1": "Voice_Default_S7_3.bank",
 "gacksung_11215_1": "Voice_Default_S7_3.bank",
 "gacksung_11216_1": "Voice_Default_S7_4.bank",
 "gacksung_11217_1": "Voice_Default_S8_3.bank",
 "get_10101_1": "Voice_Default_0.bank",
 "get_10102_1": "Voice_Default_0.bank",
 "get_10103_1": "Voice_Default_0.bank",
 "get_10104_1": "Voice_Default_S2_3.bank",
 "get_10105_1": "Voice_Default_S2_4.bank",
 "get_10106_1": "Voice_Default_S2_4.bank",
 "get_10107_1": "Voice_Default_S3_3.bank",
 "get_10108_1": "Voice_Default_S3_4.bank",
 "get_10109_1": "Voice_Default_S4_3.bank",
 "get_10110_1": "Voice_Default_S4_4.bank",
 "get_10111_1": "Voice_Default_S5_4.bank",
 "get_10112_1": "Voice_Default_S5_4.bank",
 "get_10113_1": "Voice_Default_S6_3.bank",
 "get_10114_1": "Voice_Default_S6_4.bank",
 "get_10115_1": "Voice_Default_S7_3.bank",
 "get_10116_1": "Voice_Default_S7_4.bank",
 "get_10117_1": "Voice_Default_S8_3.bank",
 "get_10201_1": "Voice_Default_0.bank",
 "get_10202_1": "Voice_Default_0.bank",
 "get_10203_1": "Voice_Default_0.bank",
 "get_10204_1": "Voice_Default_0.bank",
 "get_10205_1": "Voice_Default_S2_4.bank",
 "get_10206_1": "Voice_Default_S2_4.bank",
 "get_10207_1": "Voice_Default_S2_4.bank",
 "get_10208_1": "Voice_Default_S3_4.bank",
 "get_10209_1": "Voice_Default_S4_2.bank",
 "get_10210_1": "Voice_Default_S4_4.bank",
 "get_10211_1": "Voice_Default_S5_4.bank",
 "get_10212_1": "Voice_Default_S6_2.bank",
 "get_10213_1": "Voice_Default_S6_4.bank",
 "get_10214_1": "Voice_Default_S7_1.bank",
 "get_10215_1": "Voice_Default_S7_3.bank",
 "get_10216_1": "Voice_Default_S7_4.bank",
 "get_10301_1": "Voice_Default_0.bank",
 "get_10302_1": "Voice_Default_0.bank",
 "get_10303_1": "Voice_Default_0.bank",
 "get_10304_1": "Voice_Default_0.bank",
 "get_10305_1": "Voice_Default_S2_4.bank",
 "get_10306_1": "Voice_Default_S3_2.bank",
 "get_10307_1": "Voice_Default_S3_4.bank",
 "get_10308_1": "Voice_Default_S3_4.bank",
 "get_10309_1": "Voice_Default_S4_4.bank",
 "get_10310_1": "Voice_Default_S5_3.bank",
 "get_10311_1": "Voice_Default_S5_4.bank",
 "get_10312_1": "Voice_Default_S6_3.bank",
 "get_10313_1": "Voice_Default_S6_4.bank",
 "get_10314_1": "Voice_Default_S7_2.bank",
 "get_10315_1": "Voice_Default_S8_3.bank",
 "get_10316_1": "Voice_Default_S8_3.bank",
 "get_10401_1": "Voice_Default_0.bank",
 "get_10402_1": "Voice_Default_0.bank",
 "get_10403_1": "Voice_Default_0.bank",
 "get_10404_1": "Voice_Default_0.bank",
 "get_10405_1": "Voice_Default_S2_4.bank",
 "get_10406_1": "Voice_Default_S3_1.bank",
 "get_10407_1": "Voice_Default_S3_4.bank",
 "get_10408_1": "Voice_Default_S4_3.bank",
 "get_10409_1": "Voice_Default_S4_4.bank",
 "get_10410_1": "Voice_Default_S4_4.bank",
 "get_10411_1": "Voice_Default_S5_4.bank",
 "get_10412_1": "Voice_Default_S6_4.bank",
 "get_10413_1": "Voice_Default_S6_4.bank",
 "get_10414_1": "Voice_Default_S7_3.bank",
 "get_10415_1": "Voice_Default_S7_4.bank",
 "get_10416_1": "Voice_Default_S8_1.bank",
 "get_10501_1": "Voice_Default_0.bank",
 "get_10502_1": "Voice_Default_0.bank",
 "get_10503_1": "Voice_Default_0.bank",
 "get_10504_1": "Voice_Default_0.bank",
 "get_10505_1": "Voice_Default_S2_1.bank",
 "get_10506_1": "Voice_Default_S2_4.bank",
 "get_10507_1": "Voice_Default_S3_2.bank",
 "get_10508_1": "Voice_Default_S3_4.bank",
 "get_10509_1": "Voice_Default_S4_1.bank",
 "get_10510_1": "Voice_Default_S4_4.bank",
 "get_10511_1": "Voice_Default_S5_1.bank",
 "get_10512_1": "Voice_Default_S6_3.bank",
 "get_10513_1": "Voice_Default_S6_4.bank",
 "get_10514_1": "Voice_Default_S7_3.bank",
 "get_10515_1": "Voice_Default_S7_4.bank",
 "get_10601_1": "Voice_Default_0.bank",
 "get_10602_1": "Voice_Default_0.bank",
 "get_10603_1": "Voice_Default_0.bank",
 "get_10604_1": "Voice_Default_0.bank",
 "get_10605_1": "Voice_Default_S2_4.bank",
 "get_10606_1": "Voice_Default_S2_4.bank",
 "get_10607_1": "Voice_Default_S2_4.bank",
 "get_10608_1": "Voice_Default_S3_4.bank",
 "get_10609_1": "Voice_Default_S4_4.bank",
 "get_10610_1": "Voice_Default_S5_2.bank",
 "get_10611_1": "Voice_Default_S5_4.bank",
 "get_10612_1": "Voice_Default_S5_4.bank",
 "get_10613_1": "Voice_Default_S6_4.bank",
 "get_10614_1": "Voice_Default_S7_3.bank",
 "get_10615_1": "Voice_Default_S7_4.bank",
 "get_10616_1": "Voice_Default_S7_4.bank",
 "get_10617_1": "Voice_Default_S8_3.bank",
 "get_10701_1": "Voice_Default_0.bank",
 "get_10702_1": "Voice_Default_0.bank",
 "get_10703_1": "Voice_Default_0.bank",
 "get_10704_1": "Voice_Default_0.bank",
 "get_10705_1": "Voice_Default_S2_2.bank",
 "get_10706_1": "Voice_Default_S2_4.bank",
 "get_10707_1": "Voice_Default_S3_3.bank",
 "get_10708_1": "Voice_Default_S3_4.bank",
 "get_10709_1": "Voice_Default_S4_4.bank",
 "get_10710_1": "Voice_Default_S4_4.bank",
 "get_10710_1_A": "Voice_Default_S4_4.bank",
 "get_10711_1": "Voice_Default_S5_4.bank",
 "get_10712_1": "Voice_Default_S5_4.bank",
 "get_10713_1": "Voice_Default_S6_4.bank",
 "get_10714_1": "Voice_Default_S6_4.bank",
 "get_10715_1": "Voice_Default_S7_4.bank",
 "get_10716_1": "Voice_Default_S7_4.bank",
 "get_10717_1": "Voice_Default_S8_3.bank",
 "get_10801_1": "Voice_Default_0.bank",
 "get_10802_1": "Voice_Default_0.bank",
 "get_10803_1": "Voice_Default_0.bank",
 "get_10804_1": "Voice_Default_0.bank",
 "get_10805_1": "Voice_Default_S2_3.bank",
 "get_10806_1": "Voice_Default_S2_4.bank",
 "get_10807_1": "Voice_Default_S2_4.bank",
 "get_10808_1": "Voice_Default_S3_4.bank",
 "get_10809_1": "Voice_Default_S4_3.bank",
 "get_10810_1": "Voice_Default_S4_4.bank",
 "get_10811_1": "Voice_Default_S5_4.bank",
 "get_10812_1": "Voice_Default_S6_3.bank",
 "get_10813_1": "Voice_Default_S6_4.bank",
 "get_10814_1": "Voice_Default_S7_3.bank",
 "get_10815_1": "Voice_Default_S7_4.bank",
 "get_10816_1": "Voice_Default_S8_1.bank",
 "get_10901_1": "Voice_Default_0.bank",
 "get_10902_1": "Voice_Default_0.bank",
 "get_10903_1": "Voice_Default_0.bank",
 "get_10904_1": "Voice_Default_0.bank",
 "get_10905_1": "Voice_Default_S2_1.bank",
 "get_10906_1": "Voice_Default_S2_4.bank",
 "get_10907_1": "Voice_Default_S2_4.bank",
 "get_10908_1": "Voice_Default_S3_4.bank",
 "get_10909_1": "Voice_Default_S4_4.bank",
 "get_10910_1": "Voice_Default_S4_4.bank",
 "get_10911_1": "Voice_Default_S5_3.bank",
 "get_10912_1": "Voice_Default_S6_1.bank",
 "get_10913_1": "Voice_Default_S6_3.bank",
 "get_10914_1": "Voice_Default_S6_4.bank",
 "get_10915_1": "Voice_Default_S7_4.bank",
 "get_10916_1": "Voice_Default_S7_4.bank",
 "get_10917_1": "Voice_Default_S8_2.bank",
 "get_11001_1": "Voice_Default_0.bank",
 "get_11002_1": "Voice_Default_0.bank",
 "get_11003_1": "Voice_Default_0.bank",
 "get_11004_1": "Voice_Default_0.bank",
 "get_11005_1": "Voice_Default_0.bank",
 "get_11006_1": "Voice_Default_S2_4.bank",
 "get_11007_1": "Voice_Default_S2_4.bank",
 "get_11008_1": "Voice_Default_S3_3.bank",
 "get_11009_1": "Voice_Default_S4_3.bank",
 "get_11010_1": "Voice_Default_S5_1.bank",
 "get_11011_1": "Voice_Default_S5_3.bank",
 "get_11012_1": "Voice_Default_S5_4.bank",
 "get_11013_1": "Voice_Default_S6_3.bank",
 "get_11014_1": "Voice_Default_S6_4.bank",
 "get_11015_1": "Voice_Default_S7_3.bank",
 "get_11016_1": "Voice_Default_S8_3.bank",
 "get_11017_1": "Voice_Default_S8_3.bank",
 "get_11101_1": "Voice_Default_0.bank",
 "get_11102_1": "Voice_Default_0.bank",
 "get_11103_1": "Voice_Default_0.bank",
 "get_11104_1": "Voice_Default_0.bank",
 "get_11105_1": "Voice_Default_S2_4.bank",
 "get_11106_1": "Voice_Default_S3_3.bank",
 "get_11107_1": "Voice_Default_S3_4.bank",
 "get_11108_1": "Voice_Default_S4_1.bank",
 "get_11109_1": "Voice_Default_S4_3.bank",
 "get_11110_1": "Voice_Default_S4_4.bank",
 "get_11111_1": "Voice_Default_S5_2.bank",
 "get_11112_1": "Voice_Default_S5_4.bank",
 "get_11113_1": "Voice_Default_S6_4.bank",
 "get_11114_1": "Voice_Default_S7_1.bank",
 "get_11115_1": "Voice_Default_S7_4.bank",
 "get_11116_1": "Voice_Default_S8_3.bank",
 "get_11201_1": "Voice_Default_0.bank",
 "get_11202_1": "Voice_Default_0.bank",
 "get_11203_1": "Voice_Default_0.bank",
 "get_11204_1": "Voice_Default_0.bank",
 "get_11205_1": "Voice_Default_S2_2.bank",
 "get_11206_1": "Voice_Default_S2_4.bank",
 "get_11207_1": "Voice_Default_S3_1.bank",
 "get_11208_1": "Voice_Default_S3_4.bank",
 "get_11209_1": "Voice_Default_S4_2.bank",
 "get_11210_1": "Voice_Default_S5_3.bank",
 "get_11211_1": "Voice_Default_S5_4.bank",
 "get_11212_1": "Voice_Default_S6_1.bank",
 "get_11213_1": "Voice_Default_S6_4.bank",
 "get_11214_1": "Voice_Default_S7_3.bank",
 "get_11215_1": "Voice_Default_S7_3.bank",
 "get_11216_1": "Voice_Default_S7_4.bank",
 "get_11217_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10101_1": "Voice_Default_0.bank",
 "lobby_morning_10102_1": "Voice_Default_0.bank",
 "lobby_morning_10103_1": "Voice_Default_0.bank",
 "lobby_morning_10104_1": "Voice_Default_S2_3.bank",
 "lobby_morning_10105_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10106_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10107_1": "Voice_Default_S3_3.bank",
 "lobby_morning_10108_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10109_1": "Voice_Default_S4_3.bank",
 "lobby_morning_10110_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10111_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10112_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10113_1": "Voice_Default_S6_3.bank",
 "lobby_morning_10114_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10115_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10116_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10117_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10201_1": "Voice_Default_0.bank",
 "lobby_morning_10202_1": "Voice_Default_0.bank",
 "lobby_morning_10203_1": "Voice_Default_0.bank",
 "lobby_morning_10204_1": "Voice_Default_0.bank",
 "lobby_morning_10205_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10206_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10207_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10208_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10209_1": "Voice_Default_S4_2.bank",
 "lobby_morning_10210_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10211_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10212_1": "Voice_Default_S6_2.bank",
 "lobby_morning_10213_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10214_1": "Voice_Default_S7_1.bank",
 "lobby_morning_10215_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10216_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10301_1": "Voice_Default_0.bank",
 "lobby_morning_10302_1": "Voice_Default_0.bank",
 "lobby_morning_10303_1": "Voice_Default_0.bank",
 "lobby_morning_10304_1": "Voice_Default_0.bank",
 "lobby_morning_10305_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10306_1": "Voice_Default_S3_2.bank",
 "lobby_morning_10307_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10308_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10309_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10310_1": "Voice_Default_S5_3.bank",
 "lobby_morning_10311_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10312_1": "Voice_Default_S6_3.bank",
 "lobby_morning_10313_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10314_1": "Voice_Default_S7_2.bank",
 "lobby_morning_10315_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10316_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10401_1": "Voice_Default_0.bank",
 "lobby_morning_10402_1": "Voice_Default_0.bank",
 "lobby_morning_10403_1": "Voice_Default_0.bank",
 "lobby_morning_10404_1": "Voice_Default_0.bank",
 "lobby_morning_10405_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10406_1": "Voice_Default_S3_1.bank",
 "lobby_morning_10407_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10408_1": "Voice_Default_S4_3.bank",
 "lobby_morning_10409_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10410_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10411_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10412_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10413_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10414_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10415_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10416_1": "Voice_Default_S8_1.bank",
 "lobby_morning_10501_1": "Voice_Default_0.bank",
 "lobby_morning_10502_1": "Voice_Default_0.bank",
 "lobby_morning_10503_1": "Voice_Default_0.bank",
 "lobby_morning_10504_1": "Voice_Default_0.bank",
 "lobby_morning_10505_1": "Voice_Default_S2_1.bank",
 "lobby_morning_10506_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10507_1": "Voice_Default_S3_2.bank",
 "lobby_morning_10508_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10509_1": "Voice_Default_S4_1.bank",
 "lobby_morning_10510_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10511_1": "Voice_Default_S5_1.bank",
 "lobby_morning_10512_1": "Voice_Default_S6_3.bank",
 "lobby_morning_10513_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10514_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10515_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10601_1": "Voice_Default_0.bank",
 "lobby_morning_10602_1": "Voice_Default_0.bank",
 "lobby_morning_10603_1": "Voice_Default_0.bank",
 "lobby_morning_10604_1": "Voice_Default_0.bank",
 "lobby_morning_10605_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10606_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10607_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10608_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10609_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10610_1": "Voice_Default_S5_2.bank",
 "lobby_morning_10611_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10612_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10613_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10614_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10615_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10616_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10617_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10701_1": "Voice_Default_0.bank",
 "lobby_morning_10702_1": "Voice_Default_0.bank",
 "lobby_morning_10703_1": "Voice_Default_0.bank",
 "lobby_morning_10704_1": "Voice_Default_0.bank",
 "lobby_morning_10705_1": "Voice_Default_S2_2.bank",
 "lobby_morning_10706_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10707_1": "Voice_Default_S3_3.bank",
 "lobby_morning_10708_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10709_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10710_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10710_1_A": "Voice_Default_S4_4.bank",
 "lobby_morning_10711_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10712_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10713_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10714_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10715_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10716_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10717_1": "Voice_Default_S8_3.bank",
 "lobby_morning_10801_1": "Voice_Default_0.bank",
 "lobby_morning_10802_1": "Voice_Default_0.bank",
 "lobby_morning_10803_1": "Voice_Default_0.bank",
 "lobby_morning_10804_1": "Voice_Default_0.bank",
 "lobby_morning_10805_1": "Voice_Default_S2_3.bank",
 "lobby_morning_10806_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10807_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10808_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10809_1": "Voice_Default_S4_3.bank",
 "lobby_morning_10810_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10811_1": "Voice_Default_S5_4.bank",
 "lobby_morning_10812_1": "Voice_Default_S6_3.bank",
 "lobby_morning_10813_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10814_1": "Voice_Default_S7_3.bank",
 "lobby_morning_10815_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10816_1": "Voice_Default_S8_1.bank",
 "lobby_morning_10901_1": "Voice_Default_0.bank",
 "lobby_morning_10902_1": "Voice_Default_0.bank",
 "lobby_morning_10903_1": "Voice_Default_0.bank",
 "lobby_morning_10904_1": "Voice_Default_0.bank",
 "lobby_morning_10905_1": "Voice_Default_S2_1.bank",
 "lobby_morning_10906_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10907_1": "Voice_Default_S2_4.bank",
 "lobby_morning_10908_1": "Voice_Default_S3_4.bank",
 "lobby_morning_10909_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10910_1": "Voice_Default_S4_4.bank",
 "lobby_morning_10911_1": "Voice_Default_S5_3.bank",
 "lobby_morning_10912_1": "Voice_Default_S6_1.bank",
 "lobby_morning_10913_1": "Voice_Default_S6_3.bank",
 "lobby_morning_10914_1": "Voice_Default_S6_4.bank",
 "lobby_morning_10915_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10916_1": "Voice_Default_S7_4.bank",
 "lobby_morning_10917_1": "Voice_Default_S8_2.bank",
 "lobby_morning_11001_1": "Voice_Default_0.bank",
 "lobby_morning_11002_1": "Voice_Default_0.bank",
 "lobby_morning_11003_1": "Voice_Default_0.bank",
 "lobby_morning_11004_1": "Voice_Default_0.bank",
 "lobby_morning_11005_1": "Voice_Default_0.bank",
 "lobby_morning_11006_1": "Voice_Default_S2_4.bank",
 "lobby_morning_11007_1": "Voice_Default_S2_4.bank",
 "lobby_morning_11008_1": "Voice_Default_S3_3.bank",
 "lobby_morning_11009_1": "Voice_Default_S4_3.bank",
 "lobby_morning_11010_1": "Voice_Default_S5_1.bank",
 "lobby_morning_11011_1": "Voice_Default_S5_3.bank",
 "lobby_morning_11012_1": "Voice_Default_S5_4.bank",
 "lobby_morning_11013_1": "Voice_Default_S6_3.bank",
 "lobby_morning_11014_1": "Voice_Default_S6_4.bank",
 "lobby_morning_11015_1": "Voice_Default_S7_3.bank",
 "lobby_morning_11016_1": "Voice_Default_S8_3.bank",
 "lobby_morning_11017_1": "Voice_Default_S8_3.bank",
 "lobby_morning_11101_1": "Voice_Default_0.bank",
 "lobby_morning_11102_1": "Voice_Default_0.bank",
 "lobby_morning_11103_1": "Voice_Default_0.bank",
 "lobby_morning_11104_1": "Voice_Default_0.bank",
 "lobby_morning_11105_1": "Voice_Default_S2_4.bank",
 "lobby_morning_11106_1": "Voice_Default_S3_3.bank",
 "lobby_morning_11107_1": "Voice_Default_S3_4.bank",
 "lobby_morning_11108_1": "Voice_Default_S4_1.bank",
 "lobby_morning_11109_1": "Voice_Default_S4_3.bank",
 "lobby_morning_11110_1": "Voice_Default_S4_4.bank",
 "lobby_morning_11111_1": "Voice_Default_S5_2.bank",
 "lobby_morning_11112_1": "Voice_Default_S5_4.bank",
 "lobby_morning_11113_1": "Voice_Default_S6_4.bank",
 "lobby_morning_11114_1": "Voice_Default_S7_1.bank",
 "lobby_morning_11115_1": "Voice_Default_S7_4.bank",
 "lobby_morning_11116_1": "Voice_Default_S8_3.bank",
 "lobby_morning_11201_1": "Voice_Default_0.bank",
 "lobby_morning_11202_1": "Voice_Default_0.bank",
 "lobby_morning_11203_1": "Voice_Default_0.bank",
 "lobby_morning_11204_1": "Voice_Default_0.bank",
 "lobby_morning_11205_1": "Voice_Default_S2_2.bank",
 "lobby_morning_11206_1": "Voice_Default_S2_4.bank",
 "lobby_morning_11207_1": "Voice_Default_S3_1.bank",
 "lobby_morning_11208_1": "Voice_Default_S3_4.bank",
 "lobby_morning_11209_1": "Voice_Default_S4_2.bank",
 "lobby_morning_11210_1": "Voice_Default_S5_3.bank",
 "lobby_morning_11211_1": "Voice_Default_S5_4.bank",
 "lobby_morning_11212_1": "Voice_Default_S6_1.bank",
 "lobby_morning_11213_1": "Voice_Default_S6_4.bank",
 "lobby_morning_11214_1": "Voice_Default_S7_3.bank",
 "lobby_morning_11215_1": "Voice_Default_S7_3.bank",
 "lobby_morning_11216_1": "Voice_Default_S7_4.bank",
 "lobby_morning_11217_1": "Voice_Default_S8_3.bank",
 "lobby_night_10101_1": "Voice_Default_0.bank",
 "lobby_night_10102_1": "Voice_Default_0.bank",
 "lobby_night_10103_1": "Voice_Default_0.bank",
 "lobby_night_10104_1": "Voice_Default_S2_3.bank",
 "lobby_night_10105_1": "Voice_Default_S2_4.bank",
 "lobby_night_10106_1": "Voice_Default_S2_4.bank",
 "lobby_night_10107_1": "Voice_Default_S3_3.bank",
 "lobby_night_10108_1": "Voice_Default_S3_4.bank",
 "lobby_night_10109_1": "Voice_Default_S4_3.bank",
 "lobby_night_10110_1": "Voice_Default_S4_4.bank",
 "lobby_night_10111_1": "Voice_Default_S5_4.bank",
 "lobby_night_10112_1": "Voice_Default_S5_4.bank",
 "lobby_night_10113_1": "Voice_Default_S6_3.bank",
 "lobby_night_10114_1": "Voice_Default_S6_4.bank",
 "lobby_night_10115_1": "Voice_Default_S7_3.bank",
 "lobby_night_10116_1": "Voice_Default_S7_4.bank",
 "lobby_night_10117_1": "Voice_Default_S8_3.bank",
 "lobby_night_10201_1": "Voice_Default_0.bank",
 "lobby_night_10202_1": "Voice_Default_0.bank",
 "lobby_night_10203_1": "Voice_Default_0.bank",
 "lobby_night_10204_1": "Voice_Default_0.bank",
 "lobby_night_10205_1": "Voice_Default_S2_4.bank",
 "lobby_night_10206_1": "Voice_Default_S2_4.bank",
 "lobby_night_10207_1": "Voice_Default_S2_4.bank",
 "lobby_night_10208_1": "Voice_Default_S3_4.bank",
 "lobby_night_10209_1": "Voice_Default_S4_2.bank",
 "lobby_night_10210_1": "Voice_Default_S4_4.bank",
 "lobby_night_10211_1": "Voice_Default_S5_4.bank",
 "lobby_night_10212_1": "Voice_Default_S6_2.bank",
 "lobby_night_10213_1": "Voice_Default_S6_4.bank",
 "lobby_night_10214_1": "Voice_Default_S7_1.bank",
 "lobby_night_10215_1": "Voice_Default_S7_3.bank",
 "lobby_night_10216_1": "Voice_Default_S7_4.bank",
 "lobby_night_10301_1": "Voice_Default_0.bank",
 "lobby_night_10302_1": "Voice_Default_0.bank",
 "lobby_night_10303_1": "Voice_Default_0.bank",
 "lobby_night_10304_1": "Voice_Default_0.bank",
 "lobby_night_10305_1": "Voice_Default_S2_4.bank",
 "lobby_night_10306_1": "Voice_Default_S3_2.bank",
 "lobby_night_10307_1": "Voice_Default_S3_4.bank",
 "lobby_night_10308_1": "Voice_Default_S3_4.bank",
 "lobby_night_10309_1": "Voice_Default_S4_4.bank",
 "lobby_night_10310_1": "Voice_Default_S5_3.bank",
 "lobby_night_10311_1": "Voice_Default_S5_4.bank",
 "lobby_night_10312_1": "Voice_Default_S6_3.bank",
 "lobby_night_10313_1": "Voice_Default_S6_4.bank",
 "lobby_night_10314_1": "Voice_Default_S7_2.bank",
 "lobby_night_10315_1": "Voice_Default_S8_3.bank",
 "lobby_night_10316_1": "Voice_Default_S8_3.bank",
 "lobby_night_10401_1": "Voice_Default_0.bank",
 "lobby_night_10402_1": "Voice_Default_0.bank",
 "lobby_night_10403_1": "Voice_Default_0.bank",
 "lobby_night_10404_1": "Voice_Default_0.bank",
 "lobby_night_10405_1": "Voice_Default_S2_4.bank",
 "lobby_night_10406_1": "Voice_Default_S3_1.bank",
 "lobby_night_10407_1": "Voice_Default_S3_4.bank",
 "lobby_night_10408_1": "Voice_Default_S4_3.bank",
 "lobby_night_10409_1": "Voice_Default_S4_4.bank",
 "lobby_night_10410_1": "Voice_Default_S4_4.bank",
 "lobby_night_10411_1": "Voice_Default_S5_4.bank",
 "lobby_night_10412_1": "Voice_Default_S6_4.bank",
 "lobby_night_10413_1": "Voice_Default_S6_4.bank",
 "lobby_night_10414_1": "Voice_Default_S7_3.bank",
 "lobby_night_10415_1": "Voice_Default_S7_4.bank",
 "lobby_night_10416_1": "Voice_Default_S8_1.bank",
 "lobby_night_10501_1": "Voice_Default_0.bank",
 "lobby_night_10502_1": "Voice_Default_0.bank",
 "lobby_night_10503_1": "Voice_Default_0.bank",
 "lobby_night_10504_1": "Voice_Default_0.bank",
 "lobby_night_10505_1": "Voice_Default_S2_1.bank",
 "lobby_night_10506_1": "Voice_Default_S2_4.bank",
 "lobby_night_10507_1": "Voice_Default_S3_2.bank",
 "lobby_night_10508_1": "Voice_Default_S3_4.bank",
 "lobby_night_10509_1": "Voice_Default_S4_1.bank",
 "lobby_night_10510_1": "Voice_Default_S4_4.bank",
 "lobby_night_10511_1": "Voice_Default_S5_1.bank",
 "lobby_night_10512_1": "Voice_Default_S6_3.bank",
 "lobby_night_10513_1": "Voice_Default_S6_4.bank",
 "lobby_night_10514_1": "Voice_Default_S7_3.bank",
 "lobby_night_10515_1": "Voice_Default_S7_4.bank",
 "lobby_night_10601_1": "Voice_Default_0.bank",
 "lobby_night_10602_1": "Voice_Default_0.bank",
 "lobby_night_10603_1": "Voice_Default_0.bank",
 "lobby_night_10604_1": "Voice_Default_0.bank",
 "lobby_night_10605_1": "Voice_Default_S2_4.bank",
 "lobby_night_10606_1": "Voice_Default_S2_4.bank",
 "lobby_night_10607_1": "Voice_Default_S2_4.bank",
 "lobby_night_10608_1": "Voice_Default_S3_4.bank",
 "lobby_night_10609_1": "Voice_Default_S4_4.bank",
 "lobby_night_10610_1": "Voice_Default_S5_2.bank",
 "lobby_night_10611_1": "Voice_Default_S5_4.bank",
 "lobby_night_10612_1": "Voice_Default_S5_4.bank",
 "lobby_night_10613_1": "Voice_Default_S6_4.bank",
 "lobby_night_10614_1": "Voice_Default_S7_3.bank",
 "lobby_night_10615_1": "Voice_Default_S7_4.bank",
 "lobby_night_10616_1": "Voice_Default_S7_4.bank",
 "lobby_night_10617_1": "Voice_Default_S8_3.bank",
 "lobby_night_10701_1": "Voice_Default_0.bank",
 "lobby_night_10702_1": "Voice_Default_0.bank",
 "lobby_night_10703_1": "Voice_Default_0.bank",
 "lobby_night_10704_1": "Voice_Default_0.bank",
 "lobby_night_10705_1": "Voice_Default_S2_2.bank",
 "lobby_night_10706_1": "Voice_Default_S2_4.bank",
 "lobby_night_10707_1": "Voice_Default_S3_3.bank",
 "lobby_night_10708_1": "Voice_Default_S3_4.bank",
 "lobby_night_10709_1": "Voice_Default_S4_4.bank",
 "lobby_night_10710_1": "Voice_Default_S4_4.bank",
 "lobby_night_10710_1_A": "Voice_Default_S4_4.bank",
 "lobby_night_10711_1": "Voice_Default_S5_4.bank",
 "lobby_night_10712_1": "Voice_Default_S5_4.bank",
 "lobby_night_10713_1": "Voice_Default_S6_4.bank",
 "lobby_night_10714_1": "Voice_Default_S6_4.bank",
 "lobby_night_10715_1": "Voice_Default_S7_4.bank",
 "lobby_night_10716_1": "Voice_Default_S7_4.bank",
 "lobby_night_10717_1": "Voice_Default_S8_3.bank",
 "lobby_night_10801_1": "Voice_Default_0.bank",
 "lobby_night_10802_1": "Voice_Default_0.bank",
 "lobby_night_10803_1": "Voice_Default_0.bank",
 "lobby_night_10804_1": "Voice_Default_0.bank",
 "lobby_night_10805_1": "Voice_Default_S2_3.bank",
 "lobby_night_10806_1": "Voice_Default_S2_4.bank",
 "lobby_night_10807_1": "Voice_Default_S2_4.bank",
 "lobby_night_10808_1": "Voice_Default_S3_4.bank",
 "lobby_night_10809_1": "Voice_Default_S4_3.bank",
 "lobby_night_10810_1": "Voice_Default_S4_4.bank",
 "lobby_night_10811_1": "Voice_Default_S5_4.bank",
 "lobby_night_10812_1": "Voice_Default_S6_3.bank",
 "lobby_night_10813_1": "Voice_Default_S6_4.bank",
 "lobby_night_10814_1": "Voice_Default_S7_3.bank",
 "lobby_night_10815_1": "Voice_Default_S7_4.bank",
 "lobby_night_10816_1": "Voice_Default_S8_1.bank",
 "lobby_night_10901_1": "Voice_Default_0.bank",
 "lobby_night_10902_1": "Voice_Default_0.bank",
 "lobby_night_10903_1": "Voice_Default_0.bank",
 "lobby_night_10904_1": "Voice_Default_0.bank",
 "lobby_night_10905_1": "Voice_Default_S2_1.bank",
 "lobby_night_10906_1": "Voice_Default_S2_4.bank",
 "lobby_night_10907_1": "Voice_Default_S2_4.bank",
 "lobby_night_10908_1": "Voice_Default_S3_4.bank",
 "lobby_night_10909_1": "Voice_Default_S4_4.bank",
 "lobby_night_10910_1": "Voice_Default_S4_4.bank",
 "lobby_night_10911_1": "Voice_Default_S5_3.bank",
 "lobby_night_10912_1": "Voice_Default_S6_1.bank",
 "lobby_night_10913_1": "Voice_Default_S6_3.bank",
 "lobby_night_10914_1": "Voice_Default_S6_4.bank",
 "lobby_night_10915_1": "Voice_Default_S7_4.bank",
 "lobby_night_10916_1": "Voice_Default_S7_4.bank",
 "lobby_night_10917_1": "Voice_Default_S8_2.bank",
 "lobby_night_11001_1": "Voice_Default_0.bank",
 "lobby_night_11002_1": "Voice_Default_0.bank",
 "lobby_night_11003_1": "Voice_Default_0.bank",
 "lobby_night_11004_1": "Voice_Default_0.bank",
 "lobby_night_11005_1": "Voice_Default_0.bank",
 "lobby_night_11006_1": "Voice_Default_S2_4.bank",
 "lobby_night_11007_1": "Voice_Default_S2_4.bank",
 "lobby_night_11008_1": "Voice_Default_S3_3.bank",
 "lobby_night_11009_1": "Voice_Default_S4_3.bank",
 "lobby_night_11010_1": "Voice_Default_S5_1.bank",
 "lobby_night_11011_1": "Voice_Default_S5_3.bank",
 "lobby_night_11012_1": "Voice_Default_S5_4.bank",
 "lobby_night_11013_1": "Voice_Default_S6_3.bank",
 "lobby_night_11014_1": "Voice_Default_S6_4.bank",
 "lobby_night_11015_1": "Voice_Default_S7_3.bank",
 "lobby_night_11016_1": "Voice_Default_S8_3.bank",
 "lobby_night_11017_1": "Voice_Default_S8_3.bank",
 "lobby_night_11101_1": "Voice_Default_0.bank",
 "lobby_night_11102_1": "Voice_Default_0.bank",
 "lobby_night_11103_1": "Voice_Default_0.bank",
 "lobby_night_11104_1": "Voice_Default_0.bank",
 "lobby_night_11105_1": "Voice_Default_S2_4.bank",
 "lobby_night_11106_1": "Voice_Default_S3_3.bank",
 "lobby_night_11107_1": "Voice_Default_S3_4.bank",
 "lobby_night_11108_1": "Voice_Default_S4_1.bank",
 "lobby_night_11109_1": "Voice_Default_S4_3.bank",
 "lobby_night_11110_1": "Voice_Default_S4_4.bank",
 "lobby_night_11111_1": "Voice_Default_S5_2.bank",
 "lobby_night_11112_1": "Voice_Default_S5_4.bank",
 "lobby_night_11113_1": "Voice_Default_S6_4.bank",
 "lobby_night_11114_1": "Voice_Default_S7_1.bank",
 "lobby_night_11115_1": "Voice_Default_S7_4.bank",
 "lobby_night_11116_1": "Voice_Default_S8_3.bank",
 "lobby_night_11201_1": "Voice_Default_0.bank",
 "lobby_night_11202_1": "Voice_Default_0.bank",
 "lobby_night_11203_1": "Voice_Default_0.bank",
 "lobby_night_11204_1": "Voice_Default_0.bank",
 "lobby_night_11205_1": "Voice_Default_S2_2.bank",
 "lobby_night_11206_1": "Voice_Default_S2_4.bank",
 "lobby_night_11207_1": "Voice_Default_S3_1.bank",
 "lobby_night_11208_1": "Voice_Default_S3_4.bank",
 "lobby_night_11209_1": "Voice_Default_S4_2.bank",
 "lobby_night_11210_1": "Voice_Default_S5_3.bank",
 "lobby_night_11211_1": "Voice_Default_S5_4.bank",
 "lobby_night_11212_1": "Voice_Default_S6_1.bank",
 "lobby_night_11213_1": "Voice_Default_S6_4.bank",
 "lobby_night_11214_1": "Voice_Default_S7_3.bank",
 "lobby_night_11215_1": "Voice_Default_S7_3.bank",
 "lobby_night_11216_1": "Voice_Default_S7_4.bank",
 "lobby_night_11217_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10101_1": "Voice_Default_0.bank",
 "lobby_noon_10102_1": "Voice_Default_0.bank",
 "lobby_noon_10103_1": "Voice_Default_0.bank",
 "lobby_noon_10104_1": "Voice_Default_S2_3.bank",
 "lobby_noon_10105_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10106_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10107_1": "Voice_Default_S3_3.bank",
 "lobby_noon_10108_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10109_1": "Voice_Default_S4_3.bank",
 "lobby_noon_10110_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10111_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10112_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10113_1": "Voice_Default_S6_3.bank",
 "lobby_noon_10114_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10115_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10116_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10117_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10201_1": "Voice_Default_0.bank",
 "lobby_noon_10202_1": "Voice_Default_0.bank",
 "lobby_noon_10203_1": "Voice_Default_0.bank",
 "lobby_noon_10204_1": "Voice_Default_0.bank",
 "lobby_noon_10205_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10206_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10207_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10208_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10209_1": "Voice_Default_S4_2.bank",
 "lobby_noon_10210_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10211_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10212_1": "Voice_Default_S6_2.bank",
 "lobby_noon_10213_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10214_1": "Voice_Default_S7_1.bank",
 "lobby_noon_10215_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10216_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10301_1": "Voice_Default_0.bank",
 "lobby_noon_10302_1": "Voice_Default_0.bank",
 "lobby_noon_10303_1": "Voice_Default_0.bank",
 "lobby_noon_10304_1": "Voice_Default_0.bank",
 "lobby_noon_10305_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10306_1": "Voice_Default_S3_2.bank",
 "lobby_noon_10307_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10308_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10309_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10310_1": "Voice_Default_S5_3.bank",
 "lobby_noon_10311_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10312_1": "Voice_Default_S6_3.bank",
 "lobby_noon_10313_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10314_1": "Voice_Default_S7_2.bank",
 "lobby_noon_10315_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10316_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10401_1": "Voice_Default_0.bank",
 "lobby_noon_10402_1": "Voice_Default_0.bank",
 "lobby_noon_10403_1": "Voice_Default_0.bank",
 "lobby_noon_10404_1": "Voice_Default_0.bank",
 "lobby_noon_10405_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10406_1": "Voice_Default_S3_1.bank",
 "lobby_noon_10407_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10408_1": "Voice_Default_S4_3.bank",
 "lobby_noon_10409_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10410_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10411_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10412_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10413_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10414_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10415_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10416_1": "Voice_Default_S8_1.bank",
 "lobby_noon_10501_1": "Voice_Default_0.bank",
 "lobby_noon_10502_1": "Voice_Default_0.bank",
 "lobby_noon_10503_1": "Voice_Default_0.bank",
 "lobby_noon_10504_1": "Voice_Default_0.bank",
 "lobby_noon_10505_1": "Voice_Default_S2_1.bank",
 "lobby_noon_10506_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10507_1": "Voice_Default_S3_2.bank",
 "lobby_noon_10508_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10509_1": "Voice_Default_S4_1.bank",
 "lobby_noon_10510_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10511_1": "Voice_Default_S5_1.bank",
 "lobby_noon_10512_1": "Voice_Default_S6_3.bank",
 "lobby_noon_10513_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10514_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10515_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10601_1": "Voice_Default_0.bank",
 "lobby_noon_10602_1": "Voice_Default_0.bank",
 "lobby_noon_10603_1": "Voice_Default_0.bank",
 "lobby_noon_10604_1": "Voice_Default_0.bank",
 "lobby_noon_10605_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10606_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10607_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10608_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10609_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10610_1": "Voice_Default_S5_2.bank",
 "lobby_noon_10611_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10612_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10613_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10614_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10615_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10616_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10617_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10701_1": "Voice_Default_0.bank",
 "lobby_noon_10702_1": "Voice_Default_0.bank",
 "lobby_noon_10703_1": "Voice_Default_0.bank",
 "lobby_noon_10704_1": "Voice_Default_0.bank",
 "lobby_noon_10705_1": "Voice_Default_S2_2.bank",
 "lobby_noon_10706_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10707_1": "Voice_Default_S3_3.bank",
 "lobby_noon_10708_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10709_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10710_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10711_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10712_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10713_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10714_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10715_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10716_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10717_1": "Voice_Default_S8_3.bank",
 "lobby_noon_10801_1": "Voice_Default_0.bank",
 "lobby_noon_10802_1": "Voice_Default_0.bank",
 "lobby_noon_10803_1": "Voice_Default_0.bank",
 "lobby_noon_10804_1": "Voice_Default_0.bank",
 "lobby_noon_10805_1": "Voice_Default_S2_3.bank",
 "lobby_noon_10806_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10807_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10808_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10809_1": "Voice_Default_S4_3.bank",
 "lobby_noon_10810_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10811_1": "Voice_Default_S5_4.bank",
 "lobby_noon_10812_1": "Voice_Default_S6_3.bank",
 "lobby_noon_10813_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10814_1": "Voice_Default_S7_3.bank",
 "lobby_noon_10815_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10816_1": "Voice_Default_S8_1.bank",
 "lobby_noon_10901_1": "Voice_Default_0.bank",
 "lobby_noon_10902_1": "Voice_Default_0.bank",
 "lobby_noon_10903_1": "Voice_Default_0.bank",
 "lobby_noon_10904_1": "Voice_Default_0.bank",
 "lobby_noon_10905_1": "Voice_Default_S2_1.bank",
 "lobby_noon_10906_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10907_1": "Voice_Default_S2_4.bank",
 "lobby_noon_10908_1": "Voice_Default_S3_4.bank",
 "lobby_noon_10909_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10910_1": "Voice_Default_S4_4.bank",
 "lobby_noon_10911_1": "Voice_Default_S5_3.bank",
 "lobby_noon_10912_1": "Voice_Default_S6_1.bank",
 "lobby_noon_10913_1": "Voice_Default_S6_3.bank",
 "lobby_noon_10914_1": "Voice_Default_S6_4.bank",
 "lobby_noon_10915_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10916_1": "Voice_Default_S7_4.bank",
 "lobby_noon_10917_1": "Voice_Default_S8_2.bank",
 "lobby_noon_11001_1": "Voice_Default_0.bank",
 "lobby_noon_11002_1": "Voice_Default_0.bank",
 "lobby_noon_11003_1": "Voice_Default_0.bank",
 "lobby_noon_11004_1": "Voice_Default_0.bank",
 "lobby_noon_11005_1": "Voice_Default_0.bank",
 "lobby_noon_11006_1": "Voice_Default_S2_4.bank",
 "lobby_noon_11007_1": "Voice_Default_S2_4.bank",
 "lobby_noon_11008_1": "Voice_Default_S3_3.bank",
 "lobby_noon_11009_1": "Voice_Default_S4_3.bank",
 "lobby_noon_11010_1": "Voice_Default_S5_1.bank",
 "lobby_noon_11011_1": "Voice_Default_S5_3.bank",
 "lobby_noon_11012_1": "Voice_Default_S5_4.bank",
 "lobby_noon_11013_1": "Voice_Default_S6_3.bank",
 "lobby_noon_11014_1": "Voice_Default_S6_4.bank",
 "lobby_noon_11015_1": "Voice_Default_S7_3.bank",
 "lobby_noon_11016_1": "Voice_Default_S8_3.bank",
 "lobby_noon_11017_1": "Voice_Default_S8_3.bank",
 "lobby_noon_11101_1": "Voice_Default_0.bank",
 "lobby_noon_11102_1": "Voice_Default_0.bank",
 "lobby_noon_11103_1": "Voice_Default_0.bank",
 "lobby_noon_11104_1": "Voice_Default_0.bank",
 "lobby_noon_11105_1": "Voice_Default_S2_4.bank",
 "lobby_noon_11106_1": "Voice_Default_S3_3.bank",
 "lobby_noon_11107_1": "Voice_Default_S3_4.bank",
 "lobby_noon_11108_1": "Voice_Default_S4_1.bank",
 "lobby_noon_11109_1": "Voice_Default_S4_3.bank",
 "lobby_noon_11110_1": "Voice_Default_S4_4.bank",
 "lobby_noon_11111_1": "Voice_Default_S5_2.bank",
 "lobby_noon_11112_1": "Voice_Default_S5_4.bank",
 "lobby_noon_11113_1": "Voice_Default_S6_4.bank",
 "lobby_noon_11114_1": "Voice_Default_S7_1.bank",
 "lobby_noon_11115_1": "Voice_Default_S7_4.bank",
 "lobby_noon_11116_1": "Voice_Default_S8_3.bank",
 "lobby_noon_11201_1": "Voice_Default_0.bank",
 "lobby_noon_11202_1": "Voice_Default_0.bank",
 "lobby_noon_11203_1": "Voice_Default_0.bank",
 "lobby_noon_11204_1": "Voice_Default_0.bank",
 "lobby_noon_11205_1": "Voice_Default_S2_2.bank",
 "lobby_noon_11206_1": "Voice_Default_S2_4.bank",
 "lobby_noon_11207_1": "Voice_Default_S3_1.bank",
 "lobby_noon_11208_1": "Voice_Default_S3_4.bank",
 "lobby_noon_11209_1": "Voice_Default_S4_2.bank",
 "lobby_noon_11210_1": "Voice_Default_S5_3.bank",
 "lobby_noon_11211_1": "Voice_Default_S5_4.bank",
 "lobby_noon_11212_1": "Voice_Default_S6_1.bank",
 "lobby_noon_11213_1": "Voice_Default_S6_4.bank",
 "lobby_noon_11214_1": "Voice_Default_S7_3.bank",
 "lobby_noon_11215_1": "Voice_Default_S7_3.bank",
 "lobby_noon_11216_1": "Voice_Default_S7_4.bank",
 "lobby_noon_11217_1": "Voice_Default_S8_3.bank",
 "neglect_10101_1": "Voice_Default_0.bank",
 "neglect_10102_1": "Voice_Default_0.bank",
 "neglect_10103_1": "Voice_Default_0.bank",
 "neglect_10104_1": "Voice_Default_S2_3.bank",
 "neglect_10105_1": "Voice_Default_S2_4.bank",
 "neglect_10106_1": "Voice_Default_S2_4.bank",
 "neglect_10107_1": "Voice_Default_S3_3.bank",
 "neglect_10108_1": "Voice_Default_S3_4.bank",
 "neglect_10109_1": "Voice_Default_S4_3.bank",
 "neglect_10110_1": "Voice_Default_S4_4.bank",
 "neglect_10111_1": "Voice_Default_S5_4.bank",
 "neglect_10112_1": "Voice_Default_S5_4.bank",
 "neglect_10113_1": "Voice_Default_S6_3.bank",
 "neglect_10114_1": "Voice_Default_S6_4.bank",
 "neglect_10115_1": "Voice_Default_S7_3.bank",
 "neglect_10116_1": "Voice_Default_S7_4.bank",
 "neglect_10117_1": "Voice_Default_S8_3.bank",
 "neglect_10201_1": "Voice_Default_0.bank",
 "neglect_10202_1": "Voice_Default_0.bank",
 "neglect_10203_1": "Voice_Default_0.bank",
 "neglect_10204_1": "Voice_Default_0.bank",
 "neglect_10205_1": "Voice_Default_S2_4.bank",
 "neglect_10206_1": "Voice_Default_S2_4.bank",
 "neglect_10207_1": "Voice_Default_S2_4.bank",
 "neglect_10208_1": "Voice_Default_S3_4.bank",
 "neglect_10209_1": "Voice_Default_S4_2.bank",
 "neglect_10210_1": "Voice_Default_S4_4.bank",
 "neglect_10211_1": "Voice_Default_S5_4.bank",
 "neglect_10212_1": "Voice_Default_S6_2.bank",
 "neglect_10213_1": "Voice_Default_S6_4.bank",
 "neglect_10214_1": "Voice_Default_S7_1.bank",
 "neglect_10215_1": "Voice_Default_S7_3.bank",
 "neglect_10216_1": "Voice_Default_S7_4.bank",
 "neglect_10301_1": "Voice_Default_0.bank",
 "neglect_10302_1": "Voice_Default_0.bank",
 "neglect_10303_1": "Voice_Default_0.bank",
 "neglect_10304_1": "Voice_Default_0.bank",
 "neglect_10305_1": "Voice_Default_S2_4.bank",
 "neglect_10306_1": "Voice_Default_S3_2.bank",
 "neglect_10307_1": "Voice_Default_S3_4.bank",
 "neglect_10308_1": "Voice_Default_S3_4.bank",
 "neglect_10309_1": "Voice_Default_S4_4.bank",
 "neglect_10310_1": "Voice_Default_S5_3.bank",
 "neglect_10311_1": "Voice_Default_S5_4.bank",
 "neglect_10312_1": "Voice_Default_S6_3.bank",
 "neglect_10313_1": "Voice_Default_S6_4.bank",
 "neglect_10314_1": "Voice_Default_S7_2.bank",
 "neglect_10315_1": "Voice_Default_S8_3.bank",
 "neglect_10316_1": "Voice_Default_S8_3.bank",
 "neglect_10401_1": "Voice_Default_0.bank",
 "neglect_10402_1": "Voice_Default_0.bank",
 "neglect_10403_1": "Voice_Default_0.bank",
 "neglect_10404_1": "Voice_Default_0.bank",
 "neglect_10405_1": "Voice_Default_S2_4.bank",
 "neglect_10406_1": "Voice_Default_S3_1.bank",
 "neglect_10407_1": "Voice_Default_S3_4.bank",
 "neglect_10408_1": "Voice_Default_S4_3.bank",
 "neglect_10409_1": "Voice_Default_S4_4.bank",
 "neglect_10410_1": "Voice_Default_S4_4.bank",
 "neglect_10411_1": "Voice_Default_S5_4.bank",
 "neglect_10412_1": "Voice_Default_S6_4.bank",
 "neglect_10413_1": "Voice_Default_S6_4.bank",
 "neglect_10414_1": "Voice_Default_S7_3.bank",
 "neglect_10415_1": "Voice_Default_S7_4.bank",
 "neglect_10416_1": "Voice_Default_S8_1.bank",
 "neglect_10501_1": "Voice_Default_0.bank",
 "neglect_10502_1": "Voice_Default_0.bank",
 "neglect_10503_1": "Voice_Default_0.bank",
 "neglect_10504_1": "Voice_Default_0.bank",
 "neglect_10505_1": "Voice_Default_S2_1.bank",
 "neglect_10506_1": "Voice_Default_S2_4.bank",
 "neglect_10507_1": "Voice_Default_S3_2.bank",
 "neglect_10508_1": "Voice_Default_S3_4.bank",
 "neglect_10509_1": "Voice_Default_S4_1.bank",
 "neglect_10510_1": "Voice_Default_S4_4.bank",
 "neglect_10511_1": "Voice_Default_S5_1.bank",
 "neglect_10512_1": "Voice_Default_S6_3.bank",
 "neglect_10513_1": "Voice_Default_S6_4.bank",
 "neglect_10514_1": "Voice_Default_S7_3.bank",
 "neglect_10515_1": "Voice_Default_S7_4.bank",
 "neglect_10601_1": "Voice_Default_0.bank",
 "neglect_10602_1": "Voice_Default_0.bank",
 "neglect_10603_1": "Voice_Default_0.bank",
 "neglect_10604_1": "Voice_Default_0.bank",
 "neglect_10605_1": "Voice_Default_S2_4.bank",
 "neglect_10606_1": "Voice_Default_S2_4.bank",
 "neglect_10607_1": "Voice_Default_S2_4.bank",
 "neglect_10608_1": "Voice_Default_S3_4.bank",
 "neglect_10609_1": "Voice_Default_S4_4.bank",
 "neglect_10610_1": "Voice_Default_S5_2.bank",
 "neglect_10611_1": "Voice_Default_S5_4.bank",
 "neglect_10612_1": "Voice_Default_S5_4.bank",
 "neglect_10613_1": "Voice_Default_S6_4.bank",
 "neglect_10614_1": "Voice_Default_S7_3.bank",
 "neglect_10615_1": "Voice_Default_S7_4.bank",
 "neglect_10616_1": "Voice_Default_S7_4.bank",
 "neglect_10617_1": "Voice_Default_S8_3.bank",
 "neglect_10701_1": "Voice_Default_0.bank",
 "neglect_10702_1": "Voice_Default_0.bank",
 "neglect_10703_1": "Voice_Default_0.bank",
 "neglect_10704_1": "Voice_Default_0.bank",
 "neglect_10705_1": "Voice_Default_S2_2.bank",
 "neglect_10706_1": "Voice_Default_S2_4.bank",
 "neglect_10707_1": "Voice_Default_S3_3.bank",
 "neglect_10708_1": "Voice_Default_S3_4.bank",
 "neglect_10709_1": "Voice_Default_S4_4.bank",
 "neglect_10710_1": "Voice_Default_S4_4.bank",
 "neglect_10710_1_A": "Voice_Default_S4_4.bank",
 "neglect_10711_1": "Voice_Default_S5_4.bank",
 "neglect_10712_1": "Voice_Default_S5_4.bank",
 "neglect_10713_1": "Voice_Default_S6_4.bank",
 "neglect_10714_1": "Voice_Default_S6_4.bank",
 "neglect_10715_1": "Voice_Default_S7_4.bank",
 "neglect_10716_1": "Voice_Default_S7_4.bank",
 "neglect_10717_1": "Voice_Default_S8_3.bank",
 "neglect_10801_1": "Voice_Default_0.bank",
 "neglect_10802_1": "Voice_Default_0.bank",
 "neglect_10803_1": "Voice_Default_0.bank",
 "neglect_10804_1": "Voice_Default_0.bank",
 "neglect_10805_1": "Voice_Default_S2_3.bank",
 "neglect_10806_1": "Voice_Default_S2_4.bank",
 "neglect_10807_1": "Voice_Default_S2_4.bank",
 "neglect_10808_1": "Voice_Default_S3_4.bank",
 "neglect_10809_1": "Voice_Default_S4_3.bank",
 "neglect_10810_1": "Voice_Default_S4_4.bank",
 "neglect_10811_1": "Voice_Default_S5_4.bank",
 "neglect_10812_1": "Voice_Default_S6_3.bank",
 "neglect_10813_1": "Voice_Default_S6_4.bank",
 "neglect_10814_1": "Voice_Default_S7_3.bank",
 "neglect_10815_1": "Voice_Default_S7_4.bank",
 "neglect_10816_1": "Voice_Default_S8_1.bank",
 "neglect_10901_1": "Voice_Default_0.bank",
 "neglect_10902_1": "Voice_Default_0.bank",
 "neglect_10903_1": "Voice_Default_0.bank",
 "neglect_10904_1": "Voice_Default_0.bank",
 "neglect_10905_1": "Voice_Default_S2_1.bank",
 "neglect_10906_1": "Voice_Default_S2_4.bank",
 "neglect_10907_1": "Voice_Default_S2_4.bank",
 "neglect_10908_1": "Voice_Default_S3_4.bank",
 "neglect_10909_1": "Voice_Default_S4_4.bank",
 "neglect_10910_1": "Voice_Default_S4_4.bank",
 "neglect_10911_1": "Voice_Default_S5_3.bank",
 "neglect_10912_1": "Voice_Default_S6_1.bank",
 "neglect_10913_1": "Voice_Default_S6_3.bank",
 "neglect_10914_1": "Voice_Default_S6_4.bank",
 "neglect_10915_1": "Voice_Default_S7_4.bank",
 "neglect_10916_1": "Voice_Default_S7_4.bank",
 "neglect_10917_1": "Voice_Default_S8_2.bank",
 "neglect_11001_1": "Voice_Default_0.bank",
 "neglect_11002_1": "Voice_Default_0.bank",
 "neglect_11003_1": "Voice_Default_0.bank",
 "neglect_11004_1": "Voice_Default_0.bank",
 "neglect_11005_1": "Voice_Default_0.bank",
 "neglect_11006_1": "Voice_Default_S2_4.bank",
 "neglect_11007_1": "Voice_Default_S2_4.bank",
 "neglect_11008_1": "Voice_Default_S3_3.bank",
 "neglect_11009_1": "Voice_Default_S4_3.bank",
 "neglect_11010_1": "Voice_Default_S5_1.bank",
 "neglect_11011_1": "Voice_Default_S5_3.bank",
 "neglect_11012_1": "Voice_Default_S5_4.bank",
 "neglect_11013_1": "Voice_Default_S6_3.bank",
 "neglect_11014_1": "Voice_Default_S6_4.bank",
 "neglect_11015_1": "Voice_Default_S7_3.bank",
 "neglect_11016_1": "Voice_Default_S8_3.bank",
 "neglect_11017_1": "Voice_Default_S8_3.bank",
 "neglect_11101_1": "Voice_Default_0.bank",
 "neglect_11102_1": "Voice_Default_0.bank",
 "neglect_11103_1": "Voice_Default_0.bank",
 "neglect_11104_1": "Voice_Default_0.bank",
 "neglect_11105_1": "Voice_Default_S2_4.bank",
 "neglect_11106_1": "Voice_Default_S3_3.bank",
 "neglect_11107_1": "Voice_Default_S3_4.bank",
 "neglect_11108_1": "Voice_Default_S4_1.bank",
 "neglect_11109_1": "Voice_Default_S4_3.bank",
 "neglect_11110_1": "Voice_Default_S4_4.bank",
 "neglect_11111_1": "Voice_Default_S5_2.bank",
 "neglect_11112_1": "Voice_Default_S5_4.bank",
 "neglect_11113_1": "Voice_Default_S6_4.bank",
 "neglect_11114_1": "Voice_Default_S7_1.bank",
 "neglect_11115_1": "Voice_Default_S7_4.bank",
 "neglect_11116_1": "Voice_Default_S8_3.bank",
 "neglect_11201_1": "Voice_Default_0.bank",
 "neglect_11202_1": "Voice_Default_0.bank",
 "neglect_11203_1": "Voice_Default_0.bank",
 "neglect_11204_1": "Voice_Default_0.bank",
 "neglect_11205_1": "Voice_Default_S2_2.bank",
 "neglect_11206_1": "Voice_Default_S2_4.bank",
 "neglect_11207_1": "Voice_Default_S3_1.bank",
 "neglect_11208_1": "Voice_Default_S3_4.bank",
 "neglect_11209_1": "Voice_Default_S4_2.bank",
 "neglect_11210_1": "Voice_Default_S5_3.bank",
 "neglect_11211_1": "Voice_Default_S5_4.bank",
 "neglect_11212_1": "Voice_Default_S6_1.bank",
 "neglect_11213_1": "Voice_Default_S6_4.bank",
 "neglect_11214_1": "Voice_Default_S7_3.bank",
 "neglect_11215_1": "Voice_Default_S7_3.bank",
 "neglect_11216_1": "Voice_Default_S7_4.bank",
 "neglect_11217_1": "Voice_Default_S8_3.bank",
 "smalltalk_10101_1": "Voice_Default_0.bank",
 "smalltalk_10101_2": "Voice_Default_0.bank",
 "smalltalk_10101_3": "Voice_Default_0.bank",
 "smalltalk_10102_1": "Voice_Default_0.bank",
 "smalltalk_10102_2": "Voice_Default_0.bank",
 "smalltalk_10102_3": "Voice_Default_0.bank",
 "smalltalk_10102_4": "Voice_Default_0.bank",
 "smalltalk_10102_5": "Voice_Default_0.bank",
 "smalltalk_10103_1": "Voice_Default_0.bank",
 "smalltalk_10103_2": "Voice_Default_0.bank",
 "smalltalk_10103_3": "Voice_Default_0.bank",
 "smalltalk_10103_4": "Voice_Default_0.bank",
 "smalltalk_10103_5": "Voice_Default_0.bank",
 "smalltalk_10104_1": "Voice_Default_S2_3.bank",
 "smalltalk_10104_2": "Voice_Default_S2_3.bank",
 "smalltalk_10104_3": "Voice_Default_S2_3.bank",
 "smalltalk_10104_4": "Voice_Default_S2_3.bank",
 "smalltalk_10104_5": "Voice_Default_S2_3.bank",
 "smalltalk_10105_1": "Voice_Default_S2_4.bank",
 "smalltalk_10105_2": "Voice_Default_S2_4.bank",
 "smalltalk_10105_3": "Voice_Default_S2_4.bank",
 "smalltalk_10105_4": "Voice_Default_S2_4.bank",
 "smalltalk_10105_5": "Voice_Default_S2_4.bank",
 "smalltalk_10106_1": "Voice_Default_S2_4.bank",
 "smalltalk_10106_2": "Voice_Default_S2_4.bank",
 "smalltalk_10106_3": "Voice_Default_S2_4.bank",
 "smalltalk_10106_4": "Voice_Default_S2_4.bank",
 "smalltalk_10106_5": "Voice_Default_S2_4.bank",
 "smalltalk_10107_1": "Voice_Default_S3_3.bank",
 "smalltalk_10107_2": "Voice_Default_S3_3.bank",
 "smalltalk_10107_3": "Voice_Default_S3_3.bank",
 "smalltalk_10107_4": "Voice_Default_S3_3.bank",
 "smalltalk_10107_5": "Voice_Default_S3_3.bank",
 "smalltalk_10108_1": "Voice_Default_S3_4.bank",
 "smalltalk_10108_2": "Voice_Default_S3_4.bank",
 "smalltalk_10108_3": "Voice_Default_S3_4.bank",
 "smalltalk_10108_4": "Voice_Default_S3_4.bank",
 "smalltalk_10108_5": "Voice_Default_S3_4.bank",
 "smalltalk_10109_1": "Voice_Default_S4_3.bank",
 "smalltalk_10109_2": "Voice_Default_S4_3.bank",
 "smalltalk_10109_3": "Voice_Default_S4_3.bank",
 "smalltalk_10109_4": "Voice_Default_S4_3.bank",
 "smalltalk_10109_5": "Voice_Default_S4_3.bank",
 "smalltalk_10110_1": "Voice_Default_S4_4.bank",
 "smalltalk_10110_2": "Voice_Default_S4_4.bank",
 "smalltalk_10110_3": "Voice_Default_S4_4.bank",
 "smalltalk_10110_4": "Voice_Default_S4_4.bank",
 "smalltalk_10110_5": "Voice_Default_S4_4.bank",
 "smalltalk_10111_1": "Voice_Default_S5_4.bank",
 "smalltalk_10111_2": "Voice_Default_S5_4.bank",
 "smalltalk_10111_3": "Voice_Default_S5_4.bank",
 "smalltalk_10111_4": "Voice_Default_S5_4.bank",
 "smalltalk_10111_5": "Voice_Default_S5_4.bank",
 "smalltalk_10112_1": "Voice_Default_S5_4.bank",
 "smalltalk_10112_2": "Voice_Default_S5_4.bank",
 "smalltalk_10112_3": "Voice_Default_S5_4.bank",
 "smalltalk_10112_4": "Voice_Default_S5_4.bank",
 "smalltalk_10112_5": "Voice_Default_S5_4.bank",
 "smalltalk_10113_1": "Voice_Default_S6_3.bank",
 "smalltalk_10113_2": "Voice_Default_S6_3.bank",
 "smalltalk_10113_3": "Voice_Default_S6_3.bank",
 "smalltalk_10113_4": "Voice_Default_S6_3.bank",
 "smalltalk_10113_5": "Voice_Default_S6_3.bank",
 "smalltalk_10114_1": "Voice_Default_S6_4.bank",
 "smalltalk_10114_2": "Voice_Default_S6_4.bank",
 "smalltalk_10114_3": "Voice_Default_S6_4.bank",
 "smalltalk_10114_4": "Voice_Default_S6_4.bank",
 "smalltalk_10114_5": "Voice_Default_S6_4.bank",
 "smalltalk_10115_1": "Voice_Default_S7_3.bank",
 "smalltalk_10115_2": "Voice_Default_S7_3.bank",
 "smalltalk_10115_3": "Voice_Default_S7_3.bank",
 "smalltalk_10115_4": "Voice_Default_S7_3.bank",
 "smalltalk_10115_5": "Voice_Default_S7_3.bank",
 "smalltalk_10116_1": "Voice_Default_S7_4.bank",
 "smalltalk_10116_2": "Voice_Default_S7_4.bank",
 "smalltalk_10116_3": "Voice_Default_S7_4.bank",
 "smalltalk_10116_4": "Voice_Default_S7_4.bank",
 "smalltalk_10116_5": "Voice_Default_S7_4.bank",
 "smalltalk_10117_1": "Voice_Default_S8_3.bank",
 "smalltalk_10117_2": "Voice_Default_S8_3.bank",
 "smalltalk_10117_3": "Voice_Default_S8_3.bank",
 "smalltalk_10117_4": "Voice_Default_S8_3.bank",
 "smalltalk_10117_5": "Voice_Default_S8_3.bank",
 "smalltalk_10201_1": "Voice_Default_0.bank",
 "smalltalk_10201_2": "Voice_Default_0.bank",
 "smalltalk_10201_3": "Voice_Default_0.bank",
 "smalltalk_10202_1": "Voice_Default_0.bank",
 "smalltalk_10202_2": "Voice_Default_0.bank",
 "smalltalk_10202_3": "Voice_Default_0.bank",
 "smalltalk_10202_4": "Voice_Default_0.bank",
 "smalltalk_10202_5": "Voice_Default_0.bank",
 "smalltalk_10203_1": "Voice_Default_0.bank",
 "smalltalk_10203_2": "Voice_Default_0.bank",
 "smalltalk_10203_3": "Voice_Default_0.bank",
 "smalltalk_10203_4": "Voice_Default_0.bank",
 "smalltalk_10203_5": "Voice_Default_0.bank",
 "smalltalk_10204_1": "Voice_Default_0.bank",
 "smalltalk_10204_2": "Voice_Default_0.bank",
 "smalltalk_10204_3": "Voice_Default_0.bank",
 "smalltalk_10204_4": "Voice_Default_0.bank",
 "smalltalk_10204_5": "Voice_Default_0.bank",
 "smalltalk_10205_1": "Voice_Default_S2_4.bank",
 "smalltalk_10205_2": "Voice_Default_S2_4.bank",
 "smalltalk_10205_3": "Voice_Default_S2_4.bank",
 "smalltalk_10205_4": "Voice_Default_S2_4.bank",
 "smalltalk_10205_5": "Voice_Default_S2_4.bank",
 "smalltalk_10206_1": "Voice_Default_S2_4.bank",
 "smalltalk_10206_2": "Voice_Default_S2_4.bank",
 "smalltalk_10206_3": "Voice_Default_S2_4.bank",
 "smalltalk_10206_4": "Voice_Default_S2_4.bank",
 "smalltalk_10206_5": "Voice_Default_S2_4.bank",
 "smalltalk_10207_1": "Voice_Default_S2_4.bank",
 "smalltalk_10207_2": "Voice_Default_S2_4.bank",
 "smalltalk_10207_3": "Voice_Default_S2_4.bank",
 "smalltalk_10207_4": "Voice_Default_S2_4.bank",
 "smalltalk_10207_5": "Voice_Default_S2_4.bank",
 "smalltalk_10208_1": "Voice_Default_S3_4.bank",
 "smalltalk_10208_2": "Voice_Default_S3_4.bank",
 "smalltalk_10208_3": "Voice_Default_S3_4.bank",
 "smalltalk_10208_4": "Voice_Default_S3_4.bank",
 "smalltalk_10208_5": "Voice_Default_S3_4.bank",
 "smalltalk_10209_1": "Voice_Default_S4_2.bank",
 "smalltalk_10209_2": "Voice_Default_S4_2.bank",
 "smalltalk_10209_3": "Voice_Default_S4_2.bank",
 "smalltalk_10209_4": "Voice_Default_S4_2.bank",
 "smalltalk_10209_5": "Voice_Default_S4_2.bank",
 "smalltalk_10210_1": "Voice_Default_S4_4.bank",
 "smalltalk_10210_2": "Voice_Default_S4_4.bank",
 "smalltalk_10210_3": "Voice_Default_S4_4.bank",
 "smalltalk_10210_4": "Voice_Default_S4_4.bank",
 "smalltalk_10210_5": "Voice_Default_S4_4.bank",
 "smalltalk_10211_1": "Voice_Default_S5_4.bank",
 "smalltalk_10211_2": "Voice_Default_S5_4.bank",
 "smalltalk_10211_3": "Voice_Default_S5_4.bank",
 "smalltalk_10211_4": "Voice_Default_S5_4.bank",
 "smalltalk_10211_5": "Voice_Default_S5_4.bank",
 "smalltalk_10212_1": "Voice_Default_S6_2.bank",
 "smalltalk_10212_2": "Voice_Default_S6_2.bank",
 "smalltalk_10212_3": "Voice_Default_S6_2.bank",
 "smalltalk_10212_4": "Voice_Default_S6_2.bank",
 "smalltalk_10212_5": "Voice_Default_S6_2.bank",
 "smalltalk_10213_1": "Voice_Default_S6_4.bank",
 "smalltalk_10213_2": "Voice_Default_S6_4.bank",
 "smalltalk_10213_3": "Voice_Default_S6_4.bank",
 "smalltalk_10213_4": "Voice_Default_S6_4.bank",
 "smalltalk_10213_5": "Voice_Default_S6_4.bank",
 "smalltalk_10214_1": "Voice_Default_S7_1.bank",
 "smalltalk_10214_2": "Voice_Default_S7_1.bank",
 "smalltalk_10214_3": "Voice_Default_S7_1.bank",
 "smalltalk_10214_4": "Voice_Default_S7_1.bank",
 "smalltalk_10214_5": "Voice_Default_S7_1.bank",
 "smalltalk_10215_1": "Voice_Default_S7_3.bank",
 "smalltalk_10215_2": "Voice_Default_S7_3.bank",
 "smalltalk_10215_3": "Voice_Default_S7_3.bank",
 "smalltalk_10215_4": "Voice_Default_S7_3.bank",
 "smalltalk_10215_5": "Voice_Default_S7_3.bank",
 "smalltalk_10216_1": "Voice_Default_S7_4.bank",
 "smalltalk_10216_2": "Voice_Default_S7_4.bank",
 "smalltalk_10216_3": "Voice_Default_S7_4.bank",
 "smalltalk_10216_4": "Voice_Default_S7_4.bank",
 "smalltalk_10216_5": "Voice_Default_S7_4.bank",
 "smalltalk_10301_1": "Voice_Default_0.bank",
 "smalltalk_10301_2": "Voice_Default_0.bank",
 "smalltalk_10301_3": "Voice_Default_0.bank",
 "smalltalk_10302_1": "Voice_Default_0.bank",
 "smalltalk_10302_2": "Voice_Default_0.bank",
 "smalltalk_10302_3": "Voice_Default_0.bank",
 "smalltalk_10302_4": "Voice_Default_0.bank",
 "smalltalk_10302_5": "Voice_Default_0.bank",
 "smalltalk_10303_1": "Voice_Default_0.bank",
 "smalltalk_10303_2": "Voice_Default_0.bank",
 "smalltalk_10303_3": "Voice_Default_0.bank",
 "smalltalk_10303_4": "Voice_Default_0.bank",
 "smalltalk_10303_5": "Voice_Default_0.bank",
 "smalltalk_10304_1": "Voice_Default_0.bank",
 "smalltalk_10304_2": "Voice_Default_0.bank",
 "smalltalk_10304_3": "Voice_Default_0.bank",
 "smalltalk_10304_4": "Voice_Default_0.bank",
 "smalltalk_10304_5": "Voice_Default_0.bank",
 "smalltalk_10305_1": "Voice_Default_S2_4.bank",
 "smalltalk_10305_2": "Voice_Default_S2_4.bank",
 "smalltalk_10305_3": "Voice_Default_S2_4.bank",
 "smalltalk_10305_4": "Voice_Default_S2_4.bank",
 "smalltalk_10305_5": "Voice_Default_S2_4.bank",
 "smalltalk_10306_1": "Voice_Default_S3_2.bank",
 "smalltalk_10306_2": "Voice_Default_S3_2.bank",
 "smalltalk_10306_3": "Voice_Default_S3_2.bank",
 "smalltalk_10306_4": "Voice_Default_S3_2.bank",
 "smalltalk_10306_5": "Voice_Default_S3_2.bank",
 "smalltalk_10307_1": "Voice_Default_S3_4.bank",
 "smalltalk_10307_2": "Voice_Default_S3_4.bank",
 "smalltalk_10307_3": "Voice_Default_S3_4.bank",
 "smalltalk_10307_4": "Voice_Default_S3_4.bank",
 "smalltalk_10307_5": "Voice_Default_S3_4.bank",
 "smalltalk_10308_1": "Voice_Default_S3_4.bank",
 "smalltalk_10308_2": "Voice_Default_S3_4.bank",
 "smalltalk_10308_3": "Voice_Default_S3_4.bank",
 "smalltalk_10308_4": "Voice_Default_S3_4.bank",
 "smalltalk_10308_5": "Voice_Default_S3_4.bank",
 "smalltalk_10309_1": "Voice_Default_S4_4.bank",
 "smalltalk_10309_2": "Voice_Default_S4_4.bank",
 "smalltalk_10309_3": "Voice_Default_S4_4.bank",
 "smalltalk_10309_4": "Voice_Default_S4_4.bank",
 "smalltalk_10309_5": "Voice_Default_S4_4.bank",
 "smalltalk_10310_1": "Voice_Default_S5_3.bank",
 "smalltalk_10310_2": "Voice_Default_S5_3.bank",
 "smalltalk_10310_3": "Voice_Default_S5_3.bank",
 "smalltalk_10310_4": "Voice_Default_S5_3.bank",
 "smalltalk_10310_5": "Voice_Default_S5_3.bank",
 "smalltalk_10311_1": "Voice_Default_S5_4.bank",
 "smalltalk_10311_2": "Voice_Default_S5_4.bank",
 "smalltalk_10311_3": "Voice_Default_S5_4.bank",
 "smalltalk_10311_4": "Voice_Default_S5_4.bank",
 "smalltalk_10311_5": "Voice_Default_S5_4.bank",
 "smalltalk_10312_1": "Voice_Default_S6_3.bank",
 "smalltalk_10312_2": "Voice_Default_S6_3.bank",
 "smalltalk_10312_3": "Voice_Default_S6_3.bank",
 "smalltalk_10312_4": "Voice_Default_S6_3.bank",
 "smalltalk_10312_5": "Voice_Default_S6_3.bank",
 "smalltalk_10313_1": "Voice_Default_S6_4.bank",
 "smalltalk_10313_2": "Voice_Default_S6_4.bank",
 "smalltalk_10313_3": "Voice_Default_S6_4.bank",
 "smalltalk_10313_4": "Voice_Default_S6_4.bank",
 "smalltalk_10313_5": "Voice_Default_S6_4.bank",
 "smalltalk_10314_1": "Voice_Default_S7_2.bank",
 "smalltalk_10314_2": "Voice_Default_S7_2.bank",
 "smalltalk_10314_3": "Voice_Default_S7_2.bank",
 "smalltalk_10314_4": "Voice_Default_S7_2.bank",
 "smalltalk_10314_5": "Voice_Default_S7_2.bank",
 "smalltalk_10315_1": "Voice_Default_S8_3.bank",
 "smalltalk_10315_2": "Voice_Default_S8_3.bank",
 "smalltalk_10315_3": "Voice_Default_S8_3.bank",
 "smalltalk_10315_4": "Voice_Default_S8_3.bank",
 "smalltalk_10315_5": "Voice_Default_S8_3.bank",
 "smalltalk_10316_1": "Voice_Default_S8_3.bank",
 "smalltalk_10316_2": "Voice_Default_S8_3.bank",
 "smalltalk_10316_3": "Voice_Default_S8_3.bank",
 "smalltalk_10316_4": "Voice_Default_S8_3.bank",
 "smalltalk_10316_5": "Voice_Default_S8_3.bank",
 "smalltalk_10401_1": "Voice_Default_0.bank",
 "smalltalk_10401_2": "Voice_Default_0.bank",
 "smalltalk_10401_3": "Voice_Default_0.bank",
 "smalltalk_10402_1": "Voice_Default_0.bank",
 "smalltalk_10402_2": "Voice_Default_0.bank",
 "smalltalk_10402_3": "Voice_Default_0.bank",
 "smalltalk_10402_4": "Voice_Default_0.bank",
 "smalltalk_10402_5": "Voice_Default_0.bank",
 "smalltalk_10403_1": "Voice_Default_0.bank",
 "smalltalk_10403_2": "Voice_Default_0.bank",
 "smalltalk_10403_3": "Voice_Default_0.bank",
 "smalltalk_10403_4": "Voice_Default_0.bank",
 "smalltalk_10403_5": "Voice_Default_0.bank",
 "smalltalk_10404_1": "Voice_Default_0.bank",
 "smalltalk_10404_2": "Voice_Default_0.bank",
 "smalltalk_10404_3": "Voice_Default_0.bank",
 "smalltalk_10404_4": "Voice_Default_0.bank",
 "smalltalk_10404_5": "Voice_Default_0.bank",
 "smalltalk_10405_1": "Voice_Default_S2_4.bank",
 "smalltalk_10405_2": "Voice_Default_S2_4.bank",
 "smalltalk_10405_3": "Voice_Default_S2_4.bank",
 "smalltalk_10405_4": "Voice_Default_S2_4.bank",
 "smalltalk_10405_5": "Voice_Default_S2_4.bank",
 "smalltalk_10406_1": "Voice_Default_S3_1.bank",
 "smalltalk_10406_2": "Voice_Default_S3_1.bank",
 "smalltalk_10406_3": "Voice_Default_S3_1.bank",
 "smalltalk_10406_4": "Voice_Default_S3_1.bank",
 "smalltalk_10406_5": "Voice_Default_S3_1.bank",
 "smalltalk_10407_1": "Voice_Default_S3_4.bank",
 "smalltalk_10407_2": "Voice_Default_S3_4.bank",
 "smalltalk_10407_3": "Voice_Default_S3_4.bank",
 "smalltalk_10407_4": "Voice_Default_S3_4.bank",
 "smalltalk_10407_5": "Voice_Default_S3_4.bank",
 "smalltalk_10408_1": "Voice_Default_S4_3.bank",
 "smalltalk_10408_2": "Voice_Default_S4_3.bank",
 "smalltalk_10408_3": "Voice_Default_S4_3.bank",
 "smalltalk_10408_4": "Voice_Default_S4_3.bank",
 "smalltalk_10408_5": "Voice_Default_S4_3.bank",
 "smalltalk_10409_1": "Voice_Default_S4_4.bank",
 "smalltalk_10409_2": "Voice_Default_S4_4.bank",
 "smalltalk_10409_3": "Voice_Default_S4_4.bank",
 "smalltalk_10409_4": "Voice_Default_S4_4.bank",
 "smalltalk_10409_5": "Voice_Default_S4_4.bank",
 "smalltalk_10410_1": "Voice_Default_S4_4.bank",
 "smalltalk_10410_2": "Voice_Default_S4_4.bank",
 "smalltalk_10410_3": "Voice_Default_S4_4.bank",
 "smalltalk_10410_4": "Voice_Default_S4_4.bank",
 "smalltalk_10410_5": "Voice_Default_S4_4.bank",
 "smalltalk_10411_1": "Voice_Default_S5_4.bank",
 "smalltalk_10411_2": "Voice_Default_S5_4.bank",
 "smalltalk_10411_3": "Voice_Default_S5_4.bank",
 "smalltalk_10411_4": "Voice_Default_S5_4.bank",
 "smalltalk_10411_5": "Voice_Default_S5_4.bank",
 "smalltalk_10412_1": "Voice_Default_S6_4.bank",
 "smalltalk_10412_2": "Voice_Default_S6_4.bank",
 "smalltalk_10412_3": "Voice_Default_S6_4.bank",
 "smalltalk_10412_4": "Voice_Default_S6_4.bank",
 "smalltalk_10412_5": "Voice_Default_S6_4.bank",
 "smalltalk_10413_1": "Voice_Default_S6_4.bank",
 "smalltalk_10413_2": "Voice_Default_S6_4.bank",
 "smalltalk_10413_3": "Voice_Default_S6_4.bank",
 "smalltalk_10413_4": "Voice_Default_S6_4.bank",
 "smalltalk_10413_5": "Voice_Default_S6_4.bank",
 "smalltalk_10414_1": "Voice_Default_S7_3.bank",
 "smalltalk_10414_2": "Voice_Default_S7_3.bank",
 "smalltalk_10414_3": "Voice_Default_S7_3.bank",
 "smalltalk_10414_4": "Voice_Default_S7_3.bank",
 "smalltalk_10414_5": "Voice_Default_S7_3.bank",
 "smalltalk_10415_1": "Voice_Default_S7_4.bank",
 "smalltalk_10415_2": "Voice_Default_S7_4.bank",
 "smalltalk_10415_3": "Voice_Default_S7_4.bank",
 "smalltalk_10415_4": "Voice_Default_S7_4.bank",
 "smalltalk_10415_5": "Voice_Default_S7_4.bank",
 "smalltalk_10416_1": "Voice_Default_S8_1.bank",
 "smalltalk_10416_2": "Voice_Default_S8_1.bank",
 "smalltalk_10416_3": "Voice_Default_S8_1.bank",
 "smalltalk_10416_4": "Voice_Default_S8_1.bank",
 "smalltalk_10416_5": "Voice_Default_S8_1.bank",
 "smalltalk_10501_1": "Voice_Default_0.bank",
 "smalltalk_10501_2": "Voice_Default_0.bank",
 "smalltalk_10501_3": "Voice_Default_0.bank",
 "smalltalk_10502_1": "Voice_Default_0.bank",
 "smalltalk_10502_2": "Voice_Default_0.bank",
 "smalltalk_10502_3": "Voice_Default_0.bank",
 "smalltalk_10502_4": "Voice_Default_0.bank",
 "smalltalk_10502_5": "Voice_Default_0.bank",
 "smalltalk_10503_1": "Voice_Default_0.bank",
 "smalltalk_10503_2": "Voice_Default_0.bank",
 "smalltalk_10503_3": "Voice_Default_0.bank",
 "smalltalk_10503_4": "Voice_Default_0.bank",
 "smalltalk_10503_5": "Voice_Default_0.bank",
 "smalltalk_10504_1": "Voice_Default_0.bank",
 "smalltalk_10504_2": "Voice_Default_0.bank",
 "smalltalk_10504_3": "Voice_Default_0.bank",
 "smalltalk_10504_4": "Voice_Default_0.bank",
 "smalltalk_10504_5": "Voice_Default_0.bank",
 "smalltalk_10505_1": "Voice_Default_S2_1.bank",
 "smalltalk_10505_2": "Voice_Default_S2_1.bank",
 "smalltalk_10505_3": "Voice_Default_S2_1.bank",
 "smalltalk_10505_4": "Voice_Default_S2_1.bank",
 "smalltalk_10505_5": "Voice_Default_S2_1.bank",
 "smalltalk_10506_1": "Voice_Default_S2_4.bank",
 "smalltalk_10506_2": "Voice_Default_S2_4.bank",
 "smalltalk_10506_3": "Voice_Default_S2_4.bank",
 "smalltalk_10506_4": "Voice_Default_S2_4.bank",
 "smalltalk_10506_5": "Voice_Default_S2_4.bank",
 "smalltalk_10507_1": "Voice_Default_S3_2.bank",
 "smalltalk_10507_2": "Voice_Default_S3_2.bank",
 "smalltalk_10507_3": "Voice_Default_S3_2.bank",
 "smalltalk_10507_4": "Voice_Default_S3_2.bank",
 "smalltalk_10507_5": "Voice_Default_S3_2.bank",
 "smalltalk_10508_1": "Voice_Default_S3_4.bank",
 "smalltalk_10508_2": "Voice_Default_S3_4.bank",
 "smalltalk_10508_3": "Voice_Default_S3_4.bank",
 "smalltalk_10508_4": "Voice_Default_S3_4.bank",
 "smalltalk_10508_5": "Voice_Default_S3_4.bank",
 "smalltalk_10509_1": "Voice_Default_S4_1.bank",
 "smalltalk_10509_2": "Voice_Default_S4_1.bank",
 "smalltalk_10509_3": "Voice_Default_S4_1.bank",
 "smalltalk_10509_4": "Voice_Default_S4_1.bank",
 "smalltalk_10509_5": "Voice_Default_S4_1.bank",
 "smalltalk_10510_1": "Voice_Default_S4_4.bank",
 "smalltalk_10510_2": "Voice_Default_S4_4.bank",
 "smalltalk_10510_3": "Voice_Default_S4_4.bank",
 "smalltalk_10510_4": "Voice_Default_S4_4.bank",
 "smalltalk_10510_5": "Voice_Default_S4_4.bank",
 "smalltalk_10511_1": "Voice_Default_S5_1.bank",
 "smalltalk_10511_2": "Voice_Default_S5_1.bank",
 "smalltalk_10511_3": "Voice_Default_S5_1.bank",
 "smalltalk_10511_4": "Voice_Default_S5_1.bank",
 "smalltalk_10511_5": "Voice_Default_S5_1.bank",
 "smalltalk_10512_1": "Voice_Default_S6_3.bank",
 "smalltalk_10512_2": "Voice_Default_S6_3.bank",
 "smalltalk_10512_3": "Voice_Default_S6_3.bank",
 "smalltalk_10512_4": "Voice_Default_S6_3.bank",
 "smalltalk_10512_5": "Voice_Default_S6_3.bank",
 "smalltalk_10513_1": "Voice_Default_S6_4.bank",
 "smalltalk_10513_2": "Voice_Default_S6_4.bank",
 "smalltalk_10513_3": "Voice_Default_S6_4.bank",
 "smalltalk_10513_4": "Voice_Default_S6_4.bank",
 "smalltalk_10513_5": "Voice_Default_S6_4.bank",
 "smalltalk_10514_1": "Voice_Default_S7_3.bank",
 "smalltalk_10514_2": "Voice_Default_S7_3.bank",
 "smalltalk_10514_3": "Voice_Default_S7_3.bank",
 "smalltalk_10514_4": "Voice_Default_S7_3.bank",
 "smalltalk_10514_5": "Voice_Default_S7_3.bank",
 "smalltalk_10515_1": "Voice_Default_S7_4.bank",
 "smalltalk_10515_2": "Voice_Default_S7_4.bank",
 "smalltalk_10515_3": "Voice_Default_S7_4.bank",
 "smalltalk_10515_4": "Voice_Default_S7_4.bank",
 "smalltalk_10515_5": "Voice_Default_S7_4.bank",
 "smalltalk_10601_1": "Voice_Default_0.bank",
 "smalltalk_10601_2": "Voice_Default_0.bank",
 "smalltalk_10601_3": "Voice_Default_0.bank",
 "smalltalk_10602_1": "Voice_Default_0.bank",
 "smalltalk_10602_2": "Voice_Default_0.bank",
 "smalltalk_10602_3": "Voice_Default_0.bank",
 "smalltalk_10602_4": "Voice_Default_0.bank",
 "smalltalk_10602_5": "Voice_Default_0.bank",
 "smalltalk_10603_1": "Voice_Default_0.bank",
 "smalltalk_10603_2": "Voice_Default_0.bank",
 "smalltalk_10603_3": "Voice_Default_0.bank",
 "smalltalk_10603_4": "Voice_Default_0.bank",
 "smalltalk_10603_5": "Voice_Default_0.bank",
 "smalltalk_10604_1": "Voice_Default_0.bank",
 "smalltalk_10604_2": "Voice_Default_0.bank",
 "smalltalk_10604_3": "Voice_Default_0.bank",
 "smalltalk_10604_4": "Voice_Default_0.bank",
 "smalltalk_10604_5": "Voice_Default_0.bank",
 "smalltalk_10605_1": "Voice_Default_S2_4.bank",
 "smalltalk_10605_2": "Voice_Default_S2_4.bank",
 "smalltalk_10605_3": "Voice_Default_S2_4.bank",
 "smalltalk_10605_4": "Voice_Default_S2_4.bank",
 "smalltalk_10605_5": "Voice_Default_S2_4.bank",
 "smalltalk_10606_1": "Voice_Default_S2_4.bank",
 "smalltalk_10606_2": "Voice_Default_S2_4.bank",
 "smalltalk_10606_3": "Voice_Default_S2_4.bank",
 "smalltalk_10606_4": "Voice_Default_S2_4.bank",
 "smalltalk_10606_5": "Voice_Default_S2_4.bank",
 "smalltalk_10607_1": "Voice_Default_S2_4.bank",
 "smalltalk_10607_2": "Voice_Default_S2_4.bank",
 "smalltalk_10607_3": "Voice_Default_S2_4.bank",
 "smalltalk_10607_4": "Voice_Default_S2_4.bank",
 "smalltalk_10607_5": "Voice_Default_S2_4.bank",
 "smalltalk_10608_1": "Voice_Default_S3_4.bank",
 "smalltalk_10608_2": "Voice_Default_S3_4.bank",
 "smalltalk_10608_3": "Voice_Default_S3_4.bank",
 "smalltalk_10608_4": "Voice_Default_S3_4.bank",
 "smalltalk_10608_5": "Voice_Default_S3_4.bank",
 "smalltalk_10609_1": "Voice_Default_S4_4.bank",
 "smalltalk_10609_2": "Voice_Default_S4_4.bank",
 "smalltalk_10609_3": "Voice_Default_S4_4.bank",
 "smalltalk_10609_4": "Voice_Default_S4_4.bank",
 "smalltalk_10609_5": "Voice_Default_S4_4.bank",
 "smalltalk_10610_1": "Voice_Default_S5_2.bank",
 "smalltalk_10610_2": "Voice_Default_S5_2.bank",
 "smalltalk_10610_3": "Voice_Default_S5_2.bank",
 "smalltalk_10610_4": "Voice_Default_S5_2.bank",
 "smalltalk_10610_5": "Voice_Default_S5_2.bank",
 "smalltalk_10611_1": "Voice_Default_S5_4.bank",
 "smalltalk_10611_2": "Voice_Default_S5_4.bank",
 "smalltalk_10611_3": "Voice_Default_S5_4.bank",
 "smalltalk_10611_4": "Voice_Default_S5_4.bank",
 "smalltalk_10611_5": "Voice_Default_S5_4.bank",
 "smalltalk_10612_1": "Voice_Default_S5_4.bank",
 "smalltalk_10612_2": "Voice_Default_S5_4.bank",
 "smalltalk_10612_3": "Voice_Default_S5_4.bank",
 "smalltalk_10612_4": "Voice_Default_S5_4.bank",
 "smalltalk_10612_5": "Voice_Default_S5_4.bank",
 "smalltalk_10613_1": "Voice_Default_S6_4.bank",
 "smalltalk_10613_2": "Voice_Default_S6_4.bank",
 "smalltalk_10613_3": "Voice_Default_S6_4.bank",
 "smalltalk_10613_4": "Voice_Default_S6_4.bank",
 "smalltalk_10613_5": "Voice_Default_S6_4.bank",
 "smalltalk_10614_1": "Voice_Default_S7_3.bank",
 "smalltalk_10614_2": "Voice_Default_S7_3.bank",
 "smalltalk_10614_3": "Voice_Default_S7_3.bank",
 "smalltalk_10614_4": "Voice_Default_S7_3.bank",
 "smalltalk_10614_5": "Voice_Default_S7_3.bank",
 "smalltalk_10615_1": "Voice_Default_S7_4.bank",
 "smalltalk_10615_2": "Voice_Default_S7_4.bank",
 "smalltalk_10615_3": "Voice_Default_S7_4.bank",
 "smalltalk_10615_4": "Voice_Default_S7_4.bank",
 "smalltalk_10615_5": "Voice_Default_S7_4.bank",
 "smalltalk_10616_1": "Voice_Default_S7_4.bank",
 "smalltalk_10616_2": "Voice_Default_S7_4.bank",
 "smalltalk_10616_3": "Voice_Default_S7_4.bank",
 "smalltalk_10616_4": "Voice_Default_S7_4.bank",
 "smalltalk_10616_5": "Voice_Default_S7_4.bank",
 "smalltalk_10617_1": "Voice_Default_S8_3.bank",
 "smalltalk_10617_2": "Voice_Default_S8_3.bank",
 "smalltalk_10617_3": "Voice_Default_S8_3.bank",
 "smalltalk_10617_4": "Voice_Default_S8_3.bank",
 "smalltalk_10617_5": "Voice_Default_S8_3.bank",
 "smalltalk_10701_1": "Voice_Default_0.bank",
 "smalltalk_10701_2": "Voice_Default_0.bank",
 "smalltalk_10701_3": "Voice_Default_0.bank",
 "smalltalk_10702_1": "Voice_Default_0.bank",
 "smalltalk_10702_2": "Voice_Default_0.bank",
 "smalltalk_10702_3": "Voice_Default_0.bank",
 "smalltalk_10702_4": "Voice_Default_0.bank",
 "smalltalk_10702_5": "Voice_Default_0.bank",
 "smalltalk_10703_1": "Voice_Default_0.bank",
 "smalltalk_10703_2": "Voice_Default_0.bank",
 "smalltalk_10703_3": "Voice_Default_0.bank",
 "smalltalk_10703_4": "Voice_Default_0.bank",
 "smalltalk_10703_5": "Voice_Default_0.bank",
 "smalltalk_10704_1": "Voice_Default_0.bank",
 "smalltalk_10704_2": "Voice_Default_0.bank",
 "smalltalk_10704_3": "Voice_Default_0.bank",
 "smalltalk_10704_4": "Voice_Default_0.bank",
 "smalltalk_10704_5": "Voice_Default_0.bank",
 "smalltalk_10705_1": "Voice_Default_S2_2.bank",
 "smalltalk_10705_2": "Voice_Default_S2_2.bank",
 "smalltalk_10705_3": "Voice_Default_S2_2.bank",
 "smalltalk_10705_4": "Voice_Default_S2_2.bank",
 "smalltalk_10705_5": "Voice_Default_S2_2.bank",
 "smalltalk_10706_1": "Voice_Default_S2_4.bank",
 "smalltalk_10706_2": "Voice_Default_S2_4.bank",
 "smalltalk_10706_3": "Voice_Default_S2_4.bank",
 "smalltalk_10706_4": "Voice_Default_S2_4.bank",
 "smalltalk_10706_5": "Voice_Default_S2_4.bank",
 "smalltalk_10707_1": "Voice_Default_S3_3.bank",
 "smalltalk_10707_2": "Voice_Default_S3_3.bank",
 "smalltalk_10707_3": "Voice_Default_S3_3.bank",
 "smalltalk_10707_4": "Voice_Default_S3_3.bank",
 "smalltalk_10707_5": "Voice_Default_S3_3.bank",
 "smalltalk_10708_1": "Voice_Default_S3_4.bank",
 "smalltalk_10708_2": "Voice_Default_S3_4.bank",
 "smalltalk_10708_3": "Voice_Default_S3_4.bank",
 "smalltalk_10708_4": "Voice_Default_S3_4.bank",
 "smalltalk_10708_5": "Voice_Default_S3_4.bank",
 "smalltalk_10709_1": "Voice_Default_S4_4.bank",
 "smalltalk_10709_2": "Voice_Default_S4_4.bank",
 "smalltalk_10709_3": "Voice_Default_S4_4.bank",
 "smalltalk_10709_4": "Voice_Default_S4_4.bank",
 "smalltalk_10709_5": "Voice_Default_S4_4.bank",
 "smalltalk_10710_1": "Voice_Default_S4_4.bank",
 "smalltalk_10710_1_A": "Voice_Default_S4_4.bank",
 "smalltalk_10710_2": "Voice_Default_S4_4.bank",
 "smalltalk_10710_2_A": "Voice_Default_S4_4.bank",
 "smalltalk_10710_3": "Voice_Default_S4_4.bank",
 "smalltalk_10710_4": "Voice_Default_S4_4.bank",
 "smalltalk_10710_5": "Voice_Default_S4_4.bank",
 "smalltalk_10710_5_A": "Voice_Default_S4_4.bank",
 "smalltalk_10711_1": "Voice_Default_S5_4.bank",
 "smalltalk_10711_2": "Voice_Default_S5_4.bank",
 "smalltalk_10711_3": "Voice_Default_S5_4.bank",
 "smalltalk_10711_4": "Voice_Default_S5_4.bank",
 "smalltalk_10711_5": "Voice_Default_S5_4.bank",
 "smalltalk_10712_1": "Voice_Default_S5_4.bank",
 "smalltalk_10712_2": "Voice_Default_S5_4.bank",
 "smalltalk_10712_3": "Voice_Default_S5_4.bank",
 "smalltalk_10712_4": "Voice_Default_S5_4.bank",
 "smalltalk_10712_5": "Voice_Default_S5_4.bank",
 "smalltalk_10713_1": "Voice_Default_S6_4.bank",
 "smalltalk_10713_2": "Voice_Default_S6_4.bank",
 "smalltalk_10713_3": "Voice_Default_S6_4.bank",
 "smalltalk_10713_4": "Voice_Default_S6_4.bank",
 "smalltalk_10713_5": "Voice_Default_S6_4.bank",
 "smalltalk_10714_1": "Voice_Default_S6_4.bank",
 "smalltalk_10714_2": "Voice_Default_S6_4.bank",
 "smalltalk_10714_3": "Voice_Default_S6_4.bank",
 "smalltalk_10714_4": "Voice_Default_S6_4.bank",
 "smalltalk_10714_5": "Voice_Default_S6_4.bank",
 "smalltalk_10715_1": "Voice_Default_S7_4.bank",
 "smalltalk_10715_2": "Voice_Default_S7_4.bank",
 "smalltalk_10715_3": "Voice_Default_S7_4.bank",
 "smalltalk_10715_4": "Voice_Default_S7_4.bank",
 "smalltalk_10715_5": "Voice_Default_S7_4.bank",
 "smalltalk_10716_1": "Voice_Default_S7_4.bank",
 "smalltalk_10716_2": "Voice_Default_S7_4.bank",
 "smalltalk_10716_3": "Voice_Default_S7_4.bank",
 "smalltalk_10716_4": "Voice_Default_S7_4.bank",
 "smalltalk_10716_5": "Voice_Default_S7_4.bank",
 "smalltalk_10717_1": "Voice_Default_S8_3.bank",
 "smalltalk_10717_2": "Voice_Default_S8_3.bank",
 "smalltalk_10717_3": "Voice_Default_S8_3.bank",
 "smalltalk_10717_4": "Voice_Default_S8_3.bank",
 "smalltalk_10717_5": "Voice_Default_S8_3.bank",
 "smalltalk_10801_1": "Voice_Default_0.bank",
 "smalltalk_10801_2": "Voice_Default_0.bank",
 "smalltalk_10801_3": "Voice_Default_0.bank",
 "smalltalk_10801_4": "Voice_Default_0.bank",
 "smalltalk_10801_5": "Voice_Default_0.bank",
 "smalltalk_10802_1": "Voice_Default_0.bank",
 "smalltalk_10802_2": "Voice_Default_0.bank",
 "smalltalk_10802_3": "Voice_Default_0.bank",
 "smalltalk_10802_4": "Voice_Default_0.bank",
 "smalltalk_10802_5": "Voice_Default_0.bank",
 "smalltalk_10803_1": "Voice_Default_0.bank",
 "smalltalk_10803_2": "Voice_Default_0.bank",
 "smalltalk_10803_3": "Voice_Default_0.bank",
 "smalltalk_10803_4": "Voice_Default_0.bank",
 "smalltalk_10803_5": "Voice_Default_0.bank",
 "smalltalk_10804_1": "Voice_Default_0.bank",
 "smalltalk_10804_2": "Voice_Default_0.bank",
 "smalltalk_10804_3": "Voice_Default_0.bank",
 "smalltalk_10804_4": "Voice_Default_0.bank",
 "smalltalk_10804_5": "Voice_Default_0.bank",
 "smalltalk_10805_1": "Voice_Default_S2_3.bank",
 "smalltalk_10805_2": "Voice_Default_S2_3.bank",
 "smalltalk_10805_3": "Voice_Default_S2_3.bank",
 "smalltalk_10805_4": "Voice_Default_S2_3.bank",
 "smalltalk_10805_5": "Voice_Default_S2_3.bank",
 "smalltalk_10806_1": "Voice_Default_S2_4.bank",
 "smalltalk_10806_2": "Voice_Default_S2_4.bank",
 "smalltalk_10806_3": "Voice_Default_S2_4.bank",
 "smalltalk_10806_4": "Voice_Default_S2_4.bank",
 "smalltalk_10806_5": "Voice_Default_S2_4.bank",
 "smalltalk_10807_1": "Voice_Default_S2_4.bank",
 "smalltalk_10807_2": "Voice_Default_S2_4.bank",
 "smalltalk_10807_3": "Voice_Default_S2_4.bank",
 "smalltalk_10807_4": "Voice_Default_S2_4.bank",
 "smalltalk_10807_5": "Voice_Default_S2_4.bank",
 "smalltalk_10808_1": "Voice_Default_S3_4.bank",
 "smalltalk_10808_2": "Voice_Default_S3_4.bank",
 "smalltalk_10808_3": "Voice_Default_S3_4.bank",
 "smalltalk_10808_4": "Voice_Default_S3_4.bank",
 "smalltalk_10808_5": "Voice_Default_S3_4.bank",
 "smalltalk_10809_1": "Voice_Default_S4_3.bank",
 "smalltalk_10809_2": "Voice_Default_S4_3.bank",
 "smalltalk_10809_3": "Voice_Default_S4_3.bank",
 "smalltalk_10809_4": "Voice_Default_S4_3.bank",
 "smalltalk_10809_5": "Voice_Default_S4_3.bank",
 "smalltalk_10810_1": "Voice_Default_S4_4.bank",
 "smalltalk_10810_2": "Voice_Default_S4_4.bank",
 "smalltalk_10810_3": "Voice_Default_S4_4.bank",
 "smalltalk_10810_4": "Voice_Default_S4_4.bank",
 "smalltalk_10810_5": "Voice_Default_S4_4.bank",
 "smalltalk_10811_1": "Voice_Default_S5_4.bank",
 "smalltalk_10811_2": "Voice_Default_S5_4.bank",
 "smalltalk_10811_3": "Voice_Default_S5_4.bank",
 "smalltalk_10811_4": "Voice_Default_S5_4.bank",
 "smalltalk_10811_5": "Voice_Default_S5_4.bank",
 "smalltalk_10812_1": "Voice_Default_S6_3.bank",
 "smalltalk_10812_2": "Voice_Default_S6_3.bank",
 "smalltalk_10812_3": "Voice_Default_S6_3.bank",
 "smalltalk_10812_4": "Voice_Default_S6_3.bank",
 "smalltalk_10812_5": "Voice_Default_S6_3.bank",
 "smalltalk_10813_1": "Voice_Default_S6_4.bank",
 "smalltalk_10813_2": "Voice_Default_S6_4.bank",
 "smalltalk_10813_3": "Voice_Default_S6_4.bank",
 "smalltalk_10813_4": "Voice_Default_S6_4.bank",
 "smalltalk_10813_5": "Voice_Default_S6_4.bank",
 "smalltalk_10814_1": "Voice_Default_S7_3.bank",
 "smalltalk_10814_2": "Voice_Default_S7_3.bank",
 "smalltalk_10814_3": "Voice_Default_S7_3.bank",
 "smalltalk_10814_4": "Voice_Default_S7_3.bank",
 "smalltalk_10814_5": "Voice_Default_S7_3.bank",
 "smalltalk_10815_1": "Voice_Default_S7_4.bank",
 "smalltalk_10815_2": "Voice_Default_S7_4.bank",
 "smalltalk_10815_3": "Voice_Default_S7_4.bank",
 "smalltalk_10815_4": "Voice_Default_S7_4.bank",
 "smalltalk_10815_5": "Voice_Default_S7_4.bank",
 "smalltalk_10816_1": "Voice_Default_S8_1.bank",
 "smalltalk_10816_2": "Voice_Default_S8_1.bank",
 "smalltalk_10816_3": "Voice_Default_S8_1.bank",
 "smalltalk_10816_4": "Voice_Default_S8_1.bank",
 "smalltalk_10816_5": "Voice_Default_S8_1.bank",
 "smalltalk_10901_1": "Voice_Default_0.bank",
 "smalltalk_10901_2": "Voice_Default_0.bank",
 "smalltalk_10901_3": "Voice_Default_0.bank",
 "smalltalk_10901_4": "Voice_Default_0.bank",
 "smalltalk_10901_5": "Voice_Default_0.bank",
 "smalltalk_10902_1": "Voice_Default_0.bank",
 "smalltalk_10902_2": "Voice_Default_0.bank",
 "smalltalk_10902_3": "Voice_Default_0.bank",
 "smalltalk_10902_4": "Voice_Default_0.bank",
 "smalltalk_10902_5": "Voice_Default_0.bank",
 "smalltalk_10903_1": "Voice_Default_0.bank",
 "smalltalk_10903_2": "Voice_Default_0.bank",
 "smalltalk_10903_3": "Voice_Default_0.bank",
 "smalltalk_10903_4": "Voice_Default_0.bank",
 "smalltalk_10903_5": "Voice_Default_0.bank",
 "smalltalk_10904_1": "Voice_Default_0.bank",
 "smalltalk_10904_2": "Voice_Default_0.bank",
 "smalltalk_10904_3": "Voice_Default_0.bank",
 "smalltalk_10904_4": "Voice_Default_0.bank",
 "smalltalk_10904_5": "Voice_Default_0.bank",
 "smalltalk_10905_1": "Voice_Default_S2_1.bank",
 "smalltalk_10905_2": "Voice_Default_S2_1.bank",
 "smalltalk_10905_3": "Voice_Default_S2_1.bank",
 "smalltalk_10905_4": "Voice_Default_S2_1.bank",
 "smalltalk_10905_5": "Voice_Default_S2_1.bank",
 "smalltalk_10906_1": "Voice_Default_S2_4.bank",
 "smalltalk_10906_2": "Voice_Default_S2_4.bank",
 "smalltalk_10906_3": "Voice_Default_S2_4.bank",
 "smalltalk_10906_4": "Voice_Default_S2_4.bank",
 "smalltalk_10906_5": "Voice_Default_S2_4.bank",
 "smalltalk_10907_1": "Voice_Default_S2_4.bank",
 "smalltalk_10907_2": "Voice_Default_S2_4.bank",
 "smalltalk_10907_3": "Voice_Default_S2_4.bank",
 "smalltalk_10907_4": "Voice_Default_S2_4.bank",
 "smalltalk_10907_5": "Voice_Default_S2_4.bank",
 "smalltalk_10908_1": "Voice_Default_S3_4.bank",
 "smalltalk_10908_2": "Voice_Default_S3_4.bank",
 "smalltalk_10908_3": "Voice_Default_S3_4.bank",
 "smalltalk_10908_4": "Voice_Default_S3_4.bank",
 "smalltalk_10908_5": "Voice_Default_S3_4.bank",
 "smalltalk_10909_1": "Voice_Default_S4_4.bank",
 "smalltalk_10909_2": "Voice_Default_S4_4.bank",
 "smalltalk_10909_3": "Voice_Default_S4_4.bank",
 "smalltalk_10909_4": "Voice_Default_S4_4.bank",
 "smalltalk_10909_5": "Voice_Default_S4_4.bank",
 "smalltalk_10910_1": "Voice_Default_S4_4.bank",
 "smalltalk_10910_2": "Voice_Default_S4_4.bank",
 "smalltalk_10910_3": "Voice_Default_S4_4.bank",
 "smalltalk_10910_4": "Voice_Default_S4_4.bank",
 "smalltalk_10910_5": "Voice_Default_S4_4.bank",
 "smalltalk_10911_1": "Voice_Default_S5_3.bank",
 "smalltalk_10911_2": "Voice_Default_S5_3.bank",
 "smalltalk_10911_3": "Voice_Default_S5_3.bank",
 "smalltalk_10911_4": "Voice_Default_S5_3.bank",
 "smalltalk_10911_5": "Voice_Default_S5_3.bank",
 "smalltalk_10912_1": "Voice_Default_S6_1.bank",
 "smalltalk_10912_2": "Voice_Default_S6_1.bank",
 "smalltalk_10912_3": "Voice_Default_S6_1.bank",
 "smalltalk_10912_4": "Voice_Default_S6_1.bank",
 "smalltalk_10912_5": "Voice_Default_S6_1.bank",
 "smalltalk_10913_1": "Voice_Default_S6_3.bank",
 "smalltalk_10913_2": "Voice_Default_S6_3.bank",
 "smalltalk_10913_3": "Voice_Default_S6_3.bank",
 "smalltalk_10913_4": "Voice_Default_S6_3.bank",
 "smalltalk_10913_5": "Voice_Default_S6_3.bank",
 "smalltalk_10914_1": "Voice_Default_S6_4.bank",
 "smalltalk_10914_2": "Voice_Default_S6_4.bank",
 "smalltalk_10914_3": "Voice_Default_S6_4.bank",
 "smalltalk_10914_4": "Voice_Default_S6_4.bank",
 "smalltalk_10914_5": "Voice_Default_S6_4.bank",
 "smalltalk_10915_1": "Voice_Default_S7_4.bank",
 "smalltalk_10915_2": "Voice_Default_S7_4.bank",
 "smalltalk_10915_3": "Voice_Default_S7_4.bank",
 "smalltalk_10915_4": "Voice_Default_S7_4.bank",
 "smalltalk_10915_5": "Voice_Default_S7_4.bank",
 "smalltalk_10916_1": "Voice_Default_S7_4.bank",
 "smalltalk_10916_2": "Voice_Default_S7_4.bank",
 "smalltalk_10916_3": "Voice_Default_S7_4.bank",
 "smalltalk_10916_4": "Voice_Default_S7_4.bank",
 "smalltalk_10916_5": "Voice_Default_S7_4.bank",
 "smalltalk_10917_1": "Voice_Default_S8_2.bank",
 "smalltalk_10917_2": "Voice_Default_S8_2.bank",
 "smalltalk_10917_3": "Voice_Default_S8_2.bank",
 "smalltalk_10917_4": "Voice_Default_S8_2.bank",
 "smalltalk_10917_5": "Voice_Default_S8_2.bank",
 "smalltalk_11001_1": "Voice_Default_0.bank",
 "smalltalk_11001_2": "Voice_Default_0.bank",
 "smalltalk_11001_3": "Voice_Default_0.bank",
 "smalltalk_11001_4": "Voice_Default_0.bank",
 "smalltalk_11001_5": "Voice_Default_0.bank",
 "smalltalk_11002_1": "Voice_Default_0.bank",
 "smalltalk_11002_2": "Voice_Default_0.bank",
 "smalltalk_11002_3": "Voice_Default_0.bank",
 "smalltalk_11002_4": "Voice_Default_0.bank",
 "smalltalk_11002_5": "Voice_Default_0.bank",
 "smalltalk_11003_1": "Voice_Default_0.bank",
 "smalltalk_11003_2": "Voice_Default_0.bank",
 "smalltalk_11003_3": "Voice_Default_0.bank",
 "smalltalk_11003_4": "Voice_Default_0.bank",
 "smalltalk_11003_5": "Voice_Default_0.bank",
 "smalltalk_11004_1": "Voice_Default_0.bank",
 "smalltalk_11004_2": "Voice_Default_0.bank",
 "smalltalk_11004_3": "Voice_Default_0.bank",
 "smalltalk_11004_4": "Voice_Default_0.bank",
 "smalltalk_11004_5": "Voice_Default_0.bank",
 "smalltalk_11005_1": "Voice_Default_0.bank",
 "smalltalk_11005_2": "Voice_Default_0.bank",
 "smalltalk_11005_3": "Voice_Default_0.bank",
 "smalltalk_11005_4": "Voice_Default_0.bank",
 "smalltalk_11005_5": "Voice_Default_0.bank",
 "smalltalk_11006_1": "Voice_Default_S2_4.bank",
 "smalltalk_11006_2": "Voice_Default_S2_4.bank",
 "smalltalk_11006_3": "Voice_Default_S2_4.bank",
 "smalltalk_11006_4": "Voice_Default_S2_4.bank",
 "smalltalk_11006_5": "Voice_Default_S2_4.bank",
 "smalltalk_11007_1": "Voice_Default_S2_4.bank",
 "smalltalk_11007_2": "Voice_Default_S2_4.bank",
 "smalltalk_11007_3": "Voice_Default_S2_4.bank",
 "smalltalk_11007_4": "Voice_Default_S2_4.bank",
 "smalltalk_11007_5": "Voice_Default_S2_4.bank",
 "smalltalk_11008_1": "Voice_Default_S3_3.bank",
 "smalltalk_11008_2": "Voice_Default_S3_3.bank",
 "smalltalk_11008_3": "Voice_Default_S3_3.bank",
 "smalltalk_11008_4": "Voice_Default_S3_3.bank",
 "smalltalk_11008_5": "Voice_Default_S3_3.bank",
 "smalltalk_11009_1": "Voice_Default_S4_3.bank",
 "smalltalk_11009_2": "Voice_Default_S4_3.bank",
 "smalltalk_11009_3": "Voice_Default_S4_3.bank",
 "smalltalk_11009_4": "Voice_Default_S4_3.bank",
 "smalltalk_11009_5": "Voice_Default_S4_3.bank",
 "smalltalk_11010_1": "Voice_Default_S5_1.bank",
 "smalltalk_11010_2": "Voice_Default_S5_1.bank",
 "smalltalk_11010_3": "Voice_Default_S5_1.bank",
 "smalltalk_11010_4": "Voice_Default_S5_1.bank",
 "smalltalk_11010_5": "Voice_Default_S5_1.bank",
 "smalltalk_11011_1": "Voice_Default_S5_3.bank",
 "smalltalk_11011_2": "Voice_Default_S5_3.bank",
 "smalltalk_11011_3": "Voice_Default_S5_3.bank",
 "smalltalk_11011_4": "Voice_Default_S5_3.bank",
 "smalltalk_11011_5": "Voice_Default_S5_3.bank",
 "smalltalk_11012_1": "Voice_Default_S5_4.bank",
 "smalltalk_11012_2": "Voice_Default_S5_4.bank",
 "smalltalk_11012_3": "Voice_Default_S5_4.bank",
 "smalltalk_11012_4": "Voice_Default_S5_4.bank",
 "smalltalk_11012_5": "Voice_Default_S5_4.bank",
 "smalltalk_11013_1": "Voice_Default_S6_3.bank",
 "smalltalk_11013_2": "Voice_Default_S6_3.bank",
 "smalltalk_11013_3": "Voice_Default_S6_3.bank",
 "smalltalk_11013_4": "Voice_Default_S6_3.bank",
 "smalltalk_11013_5": "Voice_Default_S6_3.bank",
 "smalltalk_11014_1": "Voice_Default_S6_4.bank",
 "smalltalk_11014_2": "Voice_Default_S6_4.bank",
 "smalltalk_11014_3": "Voice_Default_S6_4.bank",
 "smalltalk_11014_4": "Voice_Default_S6_4.bank",
 "smalltalk_11014_5": "Voice_Default_S6_4.bank",
 "smalltalk_11015_1": "Voice_Default_S7_3.bank",
 "smalltalk_11015_2": "Voice_Default_S7_3.bank",
 "smalltalk_11015_3": "Voice_Default_S7_3.bank",
 "smalltalk_11015_4": "Voice_Default_S7_3.bank",
 "smalltalk_11015_5": "Voice_Default_S7_3.bank",
 "smalltalk_11016_1": "Voice_Default_S8_3.bank",
 "smalltalk_11016_2": "Voice_Default_S8_3.bank",
 "smalltalk_11016_3": "Voice_Default_S8_3.bank",
 "smalltalk_11016_4": "Voice_Default_S8_3.bank",
 "smalltalk_11016_5": "Voice_Default_S8_3.bank",
 "smalltalk_11017_1": "Voice_Default_S8_3.bank",
 "smalltalk_11017_2": "Voice_Default_S8_3.bank",
 "smalltalk_11017_3": "Voice_Default_S8_3.bank",
 "smalltalk_11017_4": "Voice_Default_S8_3.bank",
 "smalltalk_11017_5": "Voice_Default_S8_3.bank",
 "smalltalk_11101_1": "Voice_Default_0.bank",
 "smalltalk_11101_2": "Voice_Default_0.bank",
 "smalltalk_11101_3": "Voice_Default_0.bank",
 "smalltalk_11102_1": "Voice_Default_0.bank",
 "smalltalk_11102_2": "Voice_Default_0.bank",
 "smalltalk_11102_3": "Voice_Default_0.bank",
 "smalltalk_11102_4": "Voice_Default_0.bank",
 "smalltalk_11102_5": "Voice_Default_0.bank",
 "smalltalk_11103_1": "Voice_Default_0.bank",
 "smalltalk_11103_2": "Voice_Default_0.bank",
 "smalltalk_11103_3": "Voice_Default_0.bank",
 "smalltalk_11103_4": "Voice_Default_0.bank",
 "smalltalk_11103_5": "Voice_Default_0.bank",
 "smalltalk_11104_1": "Voice_Default_0.bank",
 "smalltalk_11104_2": "Voice_Default_0.bank",
 "smalltalk_11104_3": "Voice_Default_0.bank",
 "smalltalk_11104_4": "Voice_Default_0.bank",
 "smalltalk_11104_5": "Voice_Default_0.bank",
 "smalltalk_11105_1": "Voice_Default_S2_4.bank",
 "smalltalk_11105_2": "Voice_Default_S2_4.bank",
 "smalltalk_11105_3": "Voice_Default_S2_4.bank",
 "smalltalk_11105_4": "Voice_Default_S2_4.bank",
 "smalltalk_11105_5": "Voice_Default_S2_4.bank",
 "smalltalk_11106_1": "Voice_Default_S3_3.bank",
 "smalltalk_11106_2": "Voice_Default_S3_3.bank",
 "smalltalk_11106_3": "Voice_Default_S3_3.bank",
 "smalltalk_11106_4": "Voice_Default_S3_3.bank",
 "smalltalk_11106_5": "Voice_Default_S3_3.bank",
 "smalltalk_11107_1": "Voice_Default_S3_4.bank",
 "smalltalk_11107_2": "Voice_Default_S3_4.bank",
 "smalltalk_11107_3": "Voice_Default_S3_4.bank",
 "smalltalk_11107_4": "Voice_Default_S3_4.bank",
 "smalltalk_11107_5": "Voice_Default_S3_4.bank",
 "smalltalk_11108_1": "Voice_Default_S4_1.bank",
 "smalltalk_11108_2": "Voice_Default_S4_1.bank",
 "smalltalk_11108_3": "Voice_Default_S4_1.bank",
 "smalltalk_11108_4": "Voice_Default_S4_1.bank",
 "smalltalk_11108_5": "Voice_Default_S4_1.bank",
 "smalltalk_11109_1": "Voice_Default_S4_3.bank",
 "smalltalk_11109_2": "Voice_Default_S4_3.bank",
 "smalltalk_11109_3": "Voice_Default_S4_3.bank",
 "smalltalk_11109_4": "Voice_Default_S4_3.bank",
 "smalltalk_11109_5": "Voice_Default_S4_3.bank",
 "smalltalk_11110_1": "Voice_Default_S4_4.bank",
 "smalltalk_11110_2": "Voice_Default_S4_4.bank",
 "smalltalk_11110_3": "Voice_Default_S4_4.bank",
 "smalltalk_11110_4": "Voice_Default_S4_4.bank",
 "smalltalk_11110_5": "Voice_Default_S4_4.bank",
 "smalltalk_11111_1": "Voice_Default_S5_2.bank",
 "smalltalk_11111_2": "Voice_Default_S5_2.bank",
 "smalltalk_11111_3": "Voice_Default_S5_2.bank",
 "smalltalk_11111_4": "Voice_Default_S5_2.bank",
 "smalltalk_11111_5": "Voice_Default_S5_2.bank",
 "smalltalk_11112_1": "Voice_Default_S5_4.bank",
 "smalltalk_11112_2": "Voice_Default_S5_4.bank",
 "smalltalk_11112_3": "Voice_Default_S5_4.bank",
 "smalltalk_11112_4": "Voice_Default_S5_4.bank",
 "smalltalk_11112_5": "Voice_Default_S5_4.bank",
 "smalltalk_11113_1": "Voice_Default_S6_4.bank",
 "smalltalk_11113_2": "Voice_Default_S6_4.bank",
 "smalltalk_11113_3": "Voice_Default_S6_4.bank",
 "smalltalk_11113_4": "Voice_Default_S6_4.bank",
 "smalltalk_11113_5": "Voice_Default_S6_4.bank",
 "smalltalk_11114_1": "Voice_Default_S7_1.bank",
 "smalltalk_11114_2": "Voice_Default_S7_1.bank",
 "smalltalk_11114_3": "Voice_Default_S7_1.bank",
 "smalltalk_11114_4": "Voice_Default_S7_1.bank",
 "smalltalk_11114_5": "Voice_Default_S7_1.bank",
 "smalltalk_11115_1": "Voice_Default_S7_4.bank",
 "smalltalk_11115_2": "Voice_Default_S7_4.bank",
 "smalltalk_11115_3": "Voice_Default_S7_4.bank",
 "smalltalk_11115_4": "Voice_Default_S7_4.bank",
 "smalltalk_11115_5": "Voice_Default_S7_4.bank",
 "smalltalk_11116_1": "Voice_Default_S8_3.bank",
 "smalltalk_11116_2": "Voice_Default_S8_3.bank",
 "smalltalk_11116_3": "Voice_Default_S8_3.bank",
 "smalltalk_11116_4": "Voice_Default_S8_3.bank",
 "smalltalk_11116_5": "Voice_Default_S8_3.bank",
 "smalltalk_11201_1": "Voice_Default_0.bank",
 "smalltalk_11201_2": "Voice_Default_0.bank",
 "smalltalk_11201_3": "Voice_Default_0.bank",
 "smalltalk_11201_4": "Voice_Default_0.bank",
 "smalltalk_11201_5": "Voice_Default_0.bank",
 "smalltalk_11202_1": "Voice_Default_0.bank",
 "smalltalk_11202_2": "Voice_Default_0.bank",
 "smalltalk_11202_3": "Voice_Default_0.bank",
 "smalltalk_11202_4": "Voice_Default_0.bank",
 "smalltalk_11202_5": "Voice_Default_0.bank",
 "smalltalk_11203_1": "Voice_Default_0.bank",
 "smalltalk_11203_2": "Voice_Default_0.bank",
 "smalltalk_11203_3": "Voice_Default_0.bank",
 "smalltalk_11203_4": "Voice_Default_0.bank",
 "smalltalk_11203_5": "Voice_Default_0.bank",
 "smalltalk_11204_1": "Voice_Default_0.bank",
 "smalltalk_11204_2": "Voice_Default_0.bank",
 "smalltalk_11204_3": "Voice_Default_0.bank",
 "smalltalk_11204_4": "Voice_Default_0.bank",
 "smalltalk_11204_5": "Voice_Default_0.bank",
 "smalltalk_11205_1": "Voice_Default_S2_2.bank",
 "smalltalk_11205_2": "Voice_Default_S2_2.bank",
 "smalltalk_11205_3": "Voice_Default_S2_2.bank",
 "smalltalk_11205_4": "Voice_Default_S2_2.bank",
 "smalltalk_11205_5": "Voice_Default_S2_2.bank",
 "smalltalk_11206_1": "Voice_Default_S2_4.bank",
 "smalltalk_11206_2": "Voice_Default_S2_4.bank",
 "smalltalk_11206_3": "Voice_Default_S2_4.bank",
 "smalltalk_11206_4": "Voice_Default_S2_4.bank",
 "smalltalk_11206_5": "Voice_Default_S2_4.bank",
 "smalltalk_11207_1": "Voice_Default_S3_1.bank",
 "smalltalk_11207_2": "Voice_Default_S3_1.bank",
 "smalltalk_11207_3": "Voice_Default_S3_1.bank",
 "smalltalk_11207_4": "Voice_Default_S3_1.bank",
 "smalltalk_11207_5": "Voice_Default_S3_1.bank",
 "smalltalk_11208_1": "Voice_Default_S3_4.bank",
 "smalltalk_11208_2": "Voice_Default_S3_4.bank",
 "smalltalk_11208_3": "Voice_Default_S3_4.bank",
 "smalltalk_11208_4": "Voice_Default_S3_4.bank",
 "smalltalk_11208_5": "Voice_Default_S3_4.bank",
 "smalltalk_11209_1": "Voice_Default_S4_2.bank",
 "smalltalk_11209_2": "Voice_Default_S4_2.bank",
 "smalltalk_11209_3": "Voice_Default_S4_2.bank",
 "smalltalk_11209_4": "Voice_Default_S4_2.bank",
 "smalltalk_11209_5": "Voice_Default_S4_2.bank",
 "smalltalk_11210_1": "Voice_Default_S5_3.bank",
 "smalltalk_11210_2": "Voice_Default_S5_3.bank",
 "smalltalk_11210_3": "Voice_Default_S5_3.bank",
 "smalltalk_11210_4": "Voice_Default_S5_3.bank",
 "smalltalk_11210_5": "Voice_Default_S5_3.bank",
 "smalltalk_11211_1": "Voice_Default_S5_4.bank",
 "smalltalk_11211_2": "Voice_Default_S5_4.bank",
 "smalltalk_11211_3": "Voice_Default_S5_4.bank",
 "smalltalk_11211_4": "Voice_Default_S5_4.bank",
 "smalltalk_11211_5": "Voice_Default_S5_4.bank",
 "smalltalk_11212_1": "Voice_Default_S6_1.bank",
 "smalltalk_11212_2": "Voice_Default_S6_1.bank",
 "smalltalk_11212_3": "Voice_Default_S6_1.bank",
 "smalltalk_11212_4": "Voice_Default_S6_1.bank",
 "smalltalk_11212_5": "Voice_Default_S6_1.bank",
 "smalltalk_11213_1": "Voice_Default_S6_4.bank",
 "smalltalk_11213_2": "Voice_Default_S6_4.bank",
 "smalltalk_11213_3": "Voice_Default_S6_4.bank",
 "smalltalk_11213_4": "Voice_Default_S6_4.bank",
 "smalltalk_11213_5": "Voice_Default_S6_4.bank",
 "smalltalk_11214_1": "Voice_Default_S7_3.bank",
 "smalltalk_11214_2": "Voice_Default_S7_3.bank",
 "smalltalk_11214_3": "Voice_Default_S7_3.bank",
 "smalltalk_11214_4": "Voice_Default_S7_3.bank",
 "smalltalk_11214_5": "Voice_Default_S7_3.bank",
 "smalltalk_11215_1": "Voice_Default_S7_3.bank",
 "smalltalk_11215_2": "Voice_Default_S7_3.bank",
 "smalltalk_11215_3": "Voice_Default_S7_3.bank",
 "smalltalk_11215_4": "Voice_Default_S7_3.bank",
 "smalltalk_11215_5": "Voice_Default_S7_3.bank",
 "smalltalk_11216_1": "Voice_Default_S7_4.bank",
 "smalltalk_11216_2": "Voice_Default_S7_4.bank",
 "smalltalk_11216_3": "Voice_Default_S7_4.bank",
 "smalltalk_11216_4": "Voice_Default_S7_4.bank",
 "smalltalk_11216_5": "Voice_Default_S7_4.bank",
 "smalltalk_11217_1": "Voice_Default_S8_3.bank",
 "smalltalk_11217_2": "Voice_Default_S8_3.bank",
 "smalltalk_11217_3": "Voice_Default_S8_3.bank",
 "smalltalk_11217_4": "Voice_Default_S8_3.bank",
 "smalltalk_11217_5": "Voice_Default_S8_3.bank"
})
INDEX['pins'].update({})


def require(ok,message):
    if not ok:raise ValueError(message)

def regular(p,pin=None):
    require(p.is_absolute() and p.resolve()==p and p.is_file() and p.stat().st_size>0,'请核对游戏资源 · '+p.name)
    if pin:
        digest=hashlib.sha256()
        with p.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
        require(digest.hexdigest()==pin,
                '游戏组件已更新，暂停试听 · '+p.name)
    return p

def paths(game,key):
    require(key in INDEX['banks'],'未登记的语音')
    data=game/'LimbusCompany_Data'
    regular(game/'LimbusCompany.exe')
    dll=regular(data/'Plugins/x86_64/fmodstudio.dll',INDEX['dll'])
    folder=data/'StreamingAssets/Assets/Sound/FMODBuilds/Desktop'
    bank=INDEX['banks'][key]
    files=[]
    for leaf in ('Master.bank','Master.strings.bank','Master.assets.bank',bank,bank[:-5]+'.assets.bank'):
        files.append(regular(folder/leaf,INDEX['pins'][leaf]))
    return dll,files

class Meter(c.Structure):
    _fields_=[('samples',c.c_int),('peak',c.c_float*32),('rms',c.c_float*32),('channels',c.c_short)]

def audition(game,key,stop,*,silent=False):
    dll,files=paths(game,key)
    lib=c.CDLL(str(dll),winmode=0x900)
    def call(method,*args):
        status=getattr(lib,method)(*args)
        if status:raise ValueError('FMOD '+method.split('_')[-1]+' · '+str(status))
    def studio(op,*args):call('FMOD_Studio_'+op,*args)
    def core(op,*args):call('FMOD5_'+op,*args)
    ptr=c.c_void_p
    ref=c.byref
    system,engine,desc,instance,bank,group,dsp=[ptr() for _ in range(7)]
    state,position=c.c_int(),c.c_int()
    meter=Meter()
    studio('System_Create',ref(system),0x20200)
    try:
        studio('System_GetCoreSystem',system,ref(engine))
        if silent:core('System_SetOutput',engine,2)
        studio('System_Initialize',system,32,1,0,None)
        for path in files:
            studio('System_LoadBankFile',system,str(path).encode('utf8'),0,ref(bank))
        studio('System_GetEvent',system,('event:/Voice/'+key).encode(),ref(desc))
        core('System_GetMasterChannelGroup',engine,ref(group))
        core('ChannelGroup_GetDSP',group,0,ref(dsp))
        core('DSP_SetMeteringEnabled',dsp,1,1)
        studio('EventDescription_CreateInstance',desc,ref(instance))
        began=False
        peak=0.0
        started=time.monotonic()
        end=started+_LIMITS.get(key,18)
        try:
            if not stop.is_set():
                studio('EventInstance_SetVolume',instance,c.c_float(0.55))
                studio('EventInstance_Start',instance)
            while not stop.is_set():
                studio('System_Update',system)
                studio('EventInstance_GetPlaybackState',instance,ref(state))
                studio('EventInstance_GetTimelinePosition',instance,ref(position))
                core('DSP_GetMeteringInfo',dsp,None,ref(meter))
                if 0<meter.channels<=32:peak=max(peak,max(meter.peak[:meter.channels]))
                began=began or state.value in (0,1)
                if state.value==2:break
                require(time.monotonic()<end,'试听超时，已停止')
                stop.wait(.012)
            stopped=stop.is_set()
            require(stopped or (began and peak>0.000001),'未测到有效语音信号，未确认播放')
            return dict(stopped=stopped,signal=peak>0.000001,peak=round(peak,6),ms=int((time.monotonic()-started)*1000))
        finally:
            try:
                studio('EventInstance_Stop',instance,1)
                studio('System_Update',system)
            finally:studio('EventInstance_Release',instance)
    finally:studio('System_Release',system)


# A validated Workbench request owns at most one short-lived local audio player.
_active=None
_lock=threading.Lock()
_cancelled={}

def _player(game,key):
    stop=threading.Event()
    def listen():
        try:os.read(0,1)
        finally:stop.set()
    threading.Thread(target=listen,daemon=True).start()
    try:
        result=audition(game,key,stop,silent=os.environ.get('MOS_AUDITION_NOSOUND')=='1')
        print(json.dumps(dict(result,muted=os.environ.get('MOS_AUDITION_NOSOUND')=='1')),flush=True)
    except Exception as exc:
        message=str(exc) if isinstance(exc,ValueError) else '音频设备或资源无法打开，请核对游戏文件'
        print(json.dumps(dict(error=message)),flush=True)
        sys.exit(1)

def _stop(session):
    with _lock:
        now=time.monotonic()
        for old in list(_cancelled):
            if _cancelled[old]<now:del _cancelled[old]
        _cancelled[session]=now+30
        if len(_cancelled)>128:del _cancelled[next(iter(_cancelled))]
        if _active and session==_active[0]:
            proc=_active[1]
            if proc and proc.poll() is None:
                try:proc.stdin.close()
                except OSError:pass
        return dict(requested=True)

def _game(store):
    config=store.addon_root.parents[1]/'config/settings.json'
    try:game=Path(json.loads(config.read_bytes())['game_path']['value'])
    except (ValueError,KeyError,TypeError,OSError):raise ValueError('请先在浮士德中设置游戏目录')
    require(game.is_absolute() and game.drive and not game.drive.startswith('\\'),'请使用本机游戏目录')
    return game

def _matches(identity,entry):
    forms=_PROFILES.get(identity)
    return bool(forms and entry and entry.get('identity_id')==identity
                and not entry.get('import_source') and not entry.get('missing_package_source')
                and entry.get('asset_key')=='SD_Personality/'+forms[0]['name']+'.prefab'
                and entry.get('appearance_name')==forms[0]['name']
                and entry.get('forms')==[f['name'] for f in forms])

def annotate_personalities(catalog):
    for identity,entry in catalog.items():
        entry.pop('stock_personality_voice',None)
        if _matches(identity,entry):entry['stock_personality_voice']=True

def _personality(store,identity):
    import catalog_index,resource_catalog
    require(_matches(identity,store.catalog_snapshot()[0].get(identity)),'外观或形态已变化，请刷新')
    game=_game(store)
    catalogs=catalog_index.catalog_paths(game)
    require(len(catalogs)==len(_CATALOG),'游戏资源目录已变化，暂停试听')
    for path,pin in zip(catalogs,_CATALOG):regular(path,pin)
    root=resource_catalog.find_resource_root(game)
    require(root,'未找到模型缓存，请检查游戏资源')
    checked=set()
    result=[]
    for stage,model in enumerate(_PROFILES[identity],1):
        path=root.joinpath(*model['pair'],'__data')
        token=(path,model['bundle'])
        if token not in checked:
            regular(*token)
            checked.add(token)
        for action,key in model['voice']:
            result.append(dict(stage=stage,action=action,event=key))
    for row in result:
        if row['event'] in _PLAYER_VARIANTS:
            owner,detail,part=_PLAYER_VARIANTS[row['event']]
            if identity==owner and row['action']==detail:
                row['caption']=f'战斗记录 · 动作 {detail} · 第 {part+1} 段'

    for pos,(_,keys) in enumerate(_GALLERY.get(identity,())):
        for key in keys:result.append(dict(stage=0,action=-2-pos,event=key))
    # A speaker-level recording carries no evidence of a particular form.
    _speech_rows(result,identity,1 if len(_PROFILES[identity])==1 else 0)
    return result

# Additional stock characters use the normal catalog, model and bank checks.
_LIMITS.update({'battle_clear_10516_1': 23,
 'battle_clear_11018_1': 22,
 'battle_clear_ex_11018_1': 28,
 'battle_defeat_11018_1': 28,
 'lobby_morning_11018_1': 34,
 'lobby_night_10516_1': 20,
 'lobby_night_11018_1': 22,
 'lobby_noon_10516_1': 22,
 'lobby_noon_11018_1': 35,
 'smalltalk_10516_1': 30,
 'smalltalk_10516_2': 33,
 'smalltalk_10516_3': 34,
 'smalltalk_10516_4': 19,
 'smalltalk_11018_1': 37,
 'smalltalk_11018_2': 28,
 'smalltalk_11018_3': 24,
 'smalltalk_11018_4': 26,
 'smalltalk_11018_5': 35})
_PLAYER_VARIANTS = {'battle_s2_11018_1_1-01': ['11018', 8, 0]}
_PROFILES.update({'10516': [{'bundle': '38c62cc45a6c1a6c4a9d4300b9ac3a480ce8c38b8fdae6ea7539080ff0321c59',
            'name': '10516_Meursault_Heishou_Si_EliteAppearance',
            'pair': ['7014a9ea230c7c41cf1308752668d9b5', 'b78612e71487551e142da12d1c2de253'],
            'voice': [[7, 'battle_s2_10516_1_1'],
                      [7, 'battle_s2_10516_1_2'],
                      [8, 'battle_s2_10516_1_1-01'],
                      [8, 'battle_s2_10516_1_1'],
                      [8, 'battle_s2_10516_1_2-01'],
                      [8, 'battle_s2_10516_1_2'],
                      [8, 'battle_s2_10516_1_3-01'],
                      [8, 'battle_s2_10516_1_3'],
                      [9, 'battle_s3_10516_1'],
                      [9, 'battle_s2_10516_1_1-01'],
                      [9, 'battle_s2_10516_1_2-01'],
                      [9, 'battle_s2_10516_1_2'],
                      [9, 'battle_s2_10516_1_3-01'],
                      [9, 'battle_s2_10516_1_3'],
                      [10, 'battle_special_10516_1'],
                      [17, 'battle_s2_10516_1_1-01'],
                      [17, 'battle_s2_10516_1_1'],
                      [17, 'battle_s2_10516_1_2-01'],
                      [17, 'battle_s2_10516_1_2'],
                      [17, 'battle_s2_10516_1_3-01'],
                      [17, 'battle_s2_10516_1_3'],
                      [37, 'battle_s2_10516_1_1-01'],
                      [37, 'battle_s2_10516_1_1']]}],
 '11018': [{'bundle': 'a438ad05a39715870c28f0840507088ba20b920191921cb6fce0c68369ef35e5',
            'name': '11018_Sinclair_NightDrifterAppearance',
            'pair': ['b61432f19be5d5f4d0b5e1cb7c24a73b', 'b9384d231a7df1916688a05fc699beb7'],
            'voice': [[7, 'battle_s1_11018_1_1-02'],
                      [7, 'battle_s1_11018_1_1-01'],
                      [7, 'battle_s1_11018_1_1'],
                      [7, 'battle_s1_11018_1_2-02'],
                      [7, 'battle_s1_11018_1_2-01'],
                      [7, 'battle_s1_11018_1_2'],
                      [8, 'battle_s2_11018_1_1'],
                      [8, 'battle_s2_11018_1_3'],
                      [8, 'battle_s2_11018_1_4-01'],
                      [8, 'battle_s2_11018_1_4'],
                      [9, 'battle_special_11018_2_2'],
                      [9, 'battle_s3_11018_1_1_1'],
                      [9, 'battle_s3_11018_1_1_4'],
                      [9, 'battle_s3_11018_1_1_6'],
                      [10, 'battle_s1_11018_1_1-02'],
                      [10, 'battle_s1_11018_1_1-01'],
                      [10, 'battle_s1_11018_1_1'],
                      [10, 'battle_s1_11018_1_3'],
                      [11, 'battle_s2_11018_1_3-01'],
                      [11, 'battle_s2_11018_1_3'],
                      [11, 'battle_s2_11018_1_4'],
                      [12, 'battle_s3_11018_1_2_1'],
                      [12, 'battle_s3_11018_1_2_4'],
                      [12, 'battle_s3_11018_1_1_4'],
                      [12, 'battle_s3_11018_1_2_6'],
                      [13, 'battle_special_11018_1_2_1'],
                      [13, 'battle_special_11018_1_2_2'],
                      [13, 'battle_special_11018_1_2_3'],
                      [13, 'battle_special_11018_1_2_4'],
                      [14, 'battle_special_11018_1_1_1'],
                      [14, 'battle_special_11018_1_1_2'],
                      [14, 'battle_special_11018_1_1_3'],
                      [14, 'battle_special_11018_2_4'],
                      [14, 'battle_special_11018_1_1_4'],
                      [17, 'battle_s2_11018_1_2-01'],
                      [17, 'battle_s2_11018_1_2'],
                      [17, 'battle_s1_11018_1_3-02'],
                      [17, 'battle_s1_11018_1_3-01'],
                      [17, 'battle_s1_11018_1_3'],
                      [17, 'battle_s3_11018_1_2_3'],
                      [17, 'battle_s3_11018_1_1_3'],
                      [17, 'battle_s3_11018_1_2_5'],
                      [17, 'battle_s3_11018_1_1_5'],
                      [37, 'battle_s1_11018_1_2-02'],
                      [37, 'battle_s1_11018_1_2-01'],
                      [37, 'battle_s1_11018_1_2'],
                      [37, 'battle_s3_11018_1_2_2'],
                      [37, 'battle_s3_11018_1_1_2'],
                      [8, 'battle_s2_11018_1_1-01']]}]})
_GALLERY.update({'10516': [['Voice_Meursault_Heishou_10516.json',
            ['get_10516_1',
             'lobby_morning_10516_1',
             'lobby_noon_10516_1',
             'lobby_night_10516_1',
             'smalltalk_10516_1',
             'smalltalk_10516_2',
             'smalltalk_10516_3',
             'smalltalk_10516_4',
             'smalltalk_10516_5',
             'neglect_10516_1',
             'gacksung_10516_1',
             'formation_10516_1',
             'battleentry_10516_1',
             'battle_select_10516_1',
             'battle_endcommand_10516_1',
             'battle_enemy_break_10516_1',
             'battle_break_10516_1',
             'battle_kill_10516_1',
             'battle_dead_10516_1',
             'choice_success_p_10516_2',
             'choice_fail_n_10516_1',
             'battle_clear_10516_1',
             'battle_clear_ex_10516_1',
             'battle_defeat_10516_1']]],
 '11018': [['Voice_Sinclair_Nightdrift_11018.json',
            ['get_11018_1',
             'lobby_morning_11018_1',
             'lobby_noon_11018_1',
             'lobby_night_11018_1',
             'smalltalk_11018_1',
             'smalltalk_11018_2',
             'smalltalk_11018_3',
             'smalltalk_11018_4',
             'smalltalk_11018_5',
             'neglect_11018_1',
             'gacksung_11018_1',
             'formation_11018_1',
             'battleentry_11018_1',
             'battle_select_11018_1',
             'battle_endcommand_11018_1',
             'battle_enemy_break_11018_1',
             'battle_break_11018_1',
             'battle_kill_11018_1',
             'battle_dead_11018_1',
             'choice_success_p_11018_2',
             'choice_fail_n_11018_1',
             'battle_clear_11018_1',
             'battle_clear_ex_11018_1',
             'battle_defeat_11018_1']]]})
INDEX['banks'].update({'85SV-090_3_1-02': 'Voice_Default_S8_4.bank',
 '85SV-090_3_2-02': 'Voice_Default_S8_4.bank',
 '85SV-090_3_3-02': 'Voice_Default_S8_4.bank',
 '85SV-090_3_4-02': 'Voice_Default_S8_4.bank',
 '9SV-BAT3-BR3-1-01': 'Voice_Default_S7_3.bank',
 '9SV-BAT3-BR3-2': 'Voice_Default_S7_3.bank',
 '9SV-BAT3-BR3-3': 'Voice_Default_S7_3.bank',
 'battle_break_10516_1': 'Voice_Default_S8_4.bank',
 'battle_break_11018_1': 'Voice_Default_S8_4.bank',
 'battle_clear_10516_1': 'Voice_Default_S8_4.bank',
 'battle_clear_11018_1': 'Voice_Default_S8_4.bank',
 'battle_clear_ex_10516_1': 'Voice_Default_S8_4.bank',
 'battle_clear_ex_11018_1': 'Voice_Default_S8_4.bank',
 'battle_dead_10516_1': 'Voice_Default_S8_4.bank',
 'battle_dead_11018_1': 'Voice_Default_S8_4.bank',
 'battle_defeat_10516_1': 'Voice_Default_S8_4.bank',
 'battle_defeat_11018_1': 'Voice_Default_S8_4.bank',
 'battle_endcommand_10516_1': 'Voice_Default_S8_4.bank',
 'battle_endcommand_11018_1': 'Voice_Default_S8_4.bank',
 'battle_enemy_break_10516_1': 'Voice_Default_S8_4.bank',
 'battle_enemy_break_11018_1': 'Voice_Default_S8_4.bank',
 'battle_kill_10516_1': 'Voice_Default_S8_4.bank',
 'battle_kill_11018_1': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_1': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_1-01': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_1-02': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_2': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_2-01': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_2-02': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_3': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_3-01': 'Voice_Default_S8_4.bank',
 'battle_s1_11018_1_3-02': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_1': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_1-01': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_2': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_2-01': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_3': 'Voice_Default_S8_4.bank',
 'battle_s2_10516_1_3-01': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_1': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_1-01': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_2': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_2-01': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_3': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_3-01': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_4': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_4-01': 'Voice_Default_S8_4.bank',
 'battle_s2_11018_1_5': 'Voice_Default_S8_4.bank',
 'battle_s3_10516_1': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_1': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_2': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_3': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_4': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_5': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_1_6': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_1': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_2': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_3': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_4': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_5': 'Voice_Default_S8_4.bank',
 'battle_s3_11018_1_2_6': 'Voice_Default_S8_4.bank',
 'battle_select_10516_1': 'Voice_Default_S8_4.bank',
 'battle_select_11018_1': 'Voice_Default_S8_4.bank',
 'battle_special_10516_1': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_1_1': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_1_2': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_1_3': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_1_4': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_2_1': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_2_2': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_2_3': 'Voice_Default_S8_4.bank',
 'battle_special_11018_1_2_4': 'Voice_Default_S8_4.bank',
 'battle_special_11018_2_1': 'Voice_Default_S8_4.bank',
 'battle_special_11018_2_2': 'Voice_Default_S8_4.bank',
 'battle_special_11018_2_3': 'Voice_Default_S8_4.bank',
 'battle_special_11018_2_4': 'Voice_Default_S8_4.bank',
 'battle_special_11018_4': 'Voice_Default_S8_4.bank',
 'battleentry_10516_1': 'Voice_Default_S8_4.bank',
 'battleentry_11018_1': 'Voice_Default_S8_4.bank',
 'choice_fail_n_10516_1': 'Voice_Default_S8_4.bank',
 'choice_fail_n_11018_1': 'Voice_Default_S8_4.bank',
 'choice_success_p_10516_2': 'Voice_Default_S8_4.bank',
 'choice_success_p_11018_2': 'Voice_Default_S8_4.bank',
 'formation_10516_1': 'Voice_Default_S8_4.bank',
 'formation_11018_1': 'Voice_Default_S8_4.bank',
 'gacksung_10516_1': 'Voice_Default_S8_4.bank',
 'gacksung_11018_1': 'Voice_Default_S8_4.bank',
 'get_10516_1': 'Voice_Default_S8_4.bank',
 'get_11018_1': 'Voice_Default_S8_4.bank',
 'lobby_morning_10516_1': 'Voice_Default_S8_4.bank',
 'lobby_morning_11018_1': 'Voice_Default_S8_4.bank',
 'lobby_night_10516_1': 'Voice_Default_S8_4.bank',
 'lobby_night_11018_1': 'Voice_Default_S8_4.bank',
 'lobby_noon_10516_1': 'Voice_Default_S8_4.bank',
 'lobby_noon_11018_1': 'Voice_Default_S8_4.bank',
 'neglect_10516_1': 'Voice_Default_S8_4.bank',
 'neglect_11018_1': 'Voice_Default_S8_4.bank',
 'smalltalk_10516_1': 'Voice_Default_S8_4.bank',
 'smalltalk_10516_2': 'Voice_Default_S8_4.bank',
 'smalltalk_10516_3': 'Voice_Default_S8_4.bank',
 'smalltalk_10516_4': 'Voice_Default_S8_4.bank',
 'smalltalk_10516_5': 'Voice_Default_S8_4.bank',
 'smalltalk_11018_1': 'Voice_Default_S8_4.bank',
 'smalltalk_11018_2': 'Voice_Default_S8_4.bank',
 'smalltalk_11018_3': 'Voice_Default_S8_4.bank',
 'smalltalk_11018_4': 'Voice_Default_S8_4.bank',
 'smalltalk_11018_5': 'Voice_Default_S8_4.bank'})
# The registered event can differ from the authored cue. Keep both available.
_RECORDED_VARIANTS = {'85SV-090_3_1-02': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 0],
 '85SV-090_3_2-02': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 0],
 '85SV-090_3_3-02': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 1],
 '85SV-090_3_4-02': ['story_1286_SFamily_Mob_Named_UpgradeAppearance', 9, 2],
 '9SV-BAT3-BR3-1-01': ['story_1327_MiddleFinger_fatherAppearance', 9, 0],
 '9SV-BAT3-BR3-2': ['story_1327_MiddleFinger_fatherAppearance', 9, 2],
 '9SV-BAT3-BR3-3': ['story_1327_MiddleFinger_fatherAppearance', 9, 3]}
for _event,(_look,_action,_part) in _RECORDED_VARIANTS.items():
    INDEX['events'][_look].append([_action,_event])

_FORM_EVENTS={}
for _form_name,_entries in INDEX['events'].items():
    for _detail,_event in _entries:
        _FORM_EVENTS.setdefault(_event,{}).setdefault(_form_name,set()).add(_detail)


def _bubble_owners(fd,identity,file,key,catalog):
    # Both directions use the same translation layer path, even if the
    # recording only has an action on one of the forms.
    groups=fd._STORY_INDEX['looks']
    stages=groups.get(identity,())
    if len(stages)!=1 or not stages[0][6].get(file,{}).get(key):
        return []
    owner=stages[0][3]
    siblings=[k for k,v in groups.items() if len(v)==1 and v[0][3]==owner and v[0][6].get(file,{}).get(key)]
    if len(siblings)<2:
        return []
    names=[(catalog.get(k) or {}).get('name') or k for k in sorted(siblings)]
    return [name if names.count(name)==1 else name+'（条目 '+str(j+1)+'）' for j,name in enumerate(names)]


def _other_form_lines(store, identity, stages, rows, direct):
    """Gallery only. A sister form's action never becomes this form's attack."""
    import faust_dialogue as fd
    if len(stages)!=1 or identity in fd._VOICE_TRACKS['extra']:
        return
    look,_,_,owner,_,_,files=stages[0]
    if look!=identity or not fd.OWNER.fullmatch(owner):
        return
    blocked=fd._TRANSITION_KEYS | fd._SPEAKER_ONLY_KEYS | set(fd._SHARED_LINES)
    seen={r['event'] for r in rows}
    pending=[(file,key) for file,keys in files.items() for key,flag in keys.items()
             if flag and key in direct and key not in seen and key not in blocked
             and key in _STORY_BANKS and key in INDEX['banks'] and key not in INDEX['reference_only']]
    if not pending:
        return
    catalog=store.catalog_snapshot()[0]
    verified={}
    def physical(name):
        if name not in verified:
            verified[name]=None
            forms=fd._STORY_INDEX['looks'].get(name,[])
            entry=catalog.get(name)
            if (len(forms)==1 and forms[0][0]==name and forms[0][3]==owner
                    and name not in fd._VOICE_TRACKS['extra'] and fd._story_matches(entry,forms[0])):
                tracks=entry.get('stock_tracks') or []
                if len(tracks)==1:
                    t=tracks[0]
                    if (type(t.get('stage')) is int and t['stage']==1 and t.get('owner')==owner
                            and t.get('look')==name and type(t.get('timelines')) is int):
                        _,count,refs=fd._motion(store.root,name)
                        if count and count==t['timelines']:
                            verified[name]=(forms[0][6],refs,t)
        return verified[name]
    own=physical(identity)
    if not own:
        return
    for file,key in sorted(pending):
        if (key in own[1] or sum(key in events for events in files.values())!=1
                or not file.startswith('BattleSpeechBubbleDlg')):
            continue
        labels=[]
        for other,actions in direct[key].items():
            source=physical(other)
            if not source or other==identity:
                break
            texts,refs,track=source
            if (not texts.get(file,{}).get(key) or not track.get('voice_motions')
                    or set(refs.get(key,()))!=actions or key in fd._STAGE_LINES.get(other,{})):
                break
            label=catalog[other].get('name') or other
            labels.append(str(label)+' · 动作 '+' / '.join(map(str,sorted(actions))))
        else:
            if labels:
                rows.append(dict(stage=0,action=-1,event=key,sharedVoice=True,
                                 caption='其他形态 · '+'、'.join(sorted(labels))))


def _view(store,identity):
    if type(identity) is str and identity in _PROFILES:return _personality(store,identity)
    import faust_dialogue as fd
    require(type(identity) is str and identity in fd._STORY_INDEX['looks'],'此条目没有对应的游戏语音')
    entry=store.catalog_snapshot()[0].get(identity)
    stages=fd._STORY_INDEX['looks'][identity]
    require(fd._story_matches(entry,stages[0]),'外观已变化，请刷新')
    tracks=entry.get('stock_tracks') or []
    result=[]
    for t in tracks:
        if not t.get('voice_motions'):continue
        transitions=fd._STAGE_LINES.get(t['look'],{})
        verified=bool(transitions and t.get('timelines') is not None and
                      fd._motion(store.root,t['look'])[1] is not None)
        for action,key in INDEX['events'].get(t['look'],[]):
            row=dict(stage=t['stage'],action=action,event=key)
            if key in _RECORDED_VARIANTS:
                look,detail,part=_RECORDED_VARIANTS[key]
                if (look!=identity or action!=detail or type(t.get('stage')) is not int
                        or t['stage']!=1 or t.get('owner')!=stages[0][3]
                        or type(t.get('timelines')) is not int
                        or fd._motion(store.root,look)[1]!=t['timelines']):
                    continue
                row['caption']=f'战斗记录 · 动作 {detail} · 第 {part+1} 段'

            if key in transitions:
                if not verified or action!=transitions[key][0]:continue
                row['caption']=transitions[key][1]
            result.append(row)
    # Caption associations are independent of motion references. Never borrow an
    # event known to originate in another form, including a currently absent one.
    direct=_FORM_EVENTS
    live={(t['stage'],t['look']) for t in tracks}
    sources={}
    for n,s in enumerate(stages,1):
        for doc in s[6].values():
            for key,has_voice in doc.items():
                if has_voice and key in _STORY_BANKS and key not in direct:
                    sources.setdefault(key,set()).add((n,s[0]))
    other={key for name,group in fd._STORY_INDEX['looks'].items() if name!=identity
           for shape in group for doc in shape[6].values() for key,flag in doc.items() if flag}
    for key,owners in sorted(sources.items()):
        if owners and owners<=live:
            # Group zero is never a physical form. Action -1 means dialogue only.
            group=next(iter(owners))[0] if len(owners)==1 and key not in other else 0
            row=dict(stage=group,action=-1,event=key)
            if group:
                shape=stages[group-1]
                cue=fd._SPECIAL_SPEECH.get((shape[3],key))
                if cue and (shape[0],shape[1])==(identity,entry.get('appearance_name')):
                    current=[t for t in tracks if t.get('look')==shape[0] and t.get('owner')==shape[3]
                             and type(t.get('stage')) is int and t['stage']==group]
                    if len(current)==1:
                        count=current[0].get('timelines')
                        if type(count) is int and count>0 and fd._motion(store.root,shape[0])[1]==count:
                            row['caption']=cue
            result.append(row)
    for track in tracks:
        pos=track['stage']
        if type(pos) is not int or not 1<=pos<=len(stages):continue
        stage=stages[pos-1]
        if (stage[3] in _SPEECH and track.get('look')==stage[0] and track.get('owner')==stage[3]
                and type(track.get('timelines')) is int and track['timelines']>0
                and fd._motion(store.root,stage[0])[1]==track['timelines']):
            # An owner with several physical models has no proven stage for
            # an unbound recording. Never present it as a specific skill.
            choices=_UNBOUND_FORMS.get(stage[3])
            if choices and (stage[0] not in choices or
                    sum(1 for t in tracks if t.get('stage')==pos)!=1):
                continue
            _speech_rows(result,stage[3],0 if choices and len(choices)>1 else pos)
    # A shared UnitScript is evidence for audition only, never for a particular
    # action or phase. Keep the original physical tracks and text owners first.
    existing={row['event'] for row in result}
    for track in tracks:
        pos=track.get('stage')
        if type(pos) is not int or not 1<=pos<=len(stages):continue
        look,model,_,owner=stages[pos-1][:4]
        events=_SCRIPT_SPEECH.get(look)
        if (not events or look!='story_'+model or track.get('look')!=look or track.get('owner')!=owner
                or track.get('timelines') is None or fd._motion(store.root,look)[1]!=track['timelines']):continue
        for key,(bank,label) in events.items():
            if (key in existing or key in INDEX['reference_only'] or INDEX['banks'].get(key)!=bank
                    or key in fd._STAGE_LINES.get(look,{})):continue
            result.append(dict(stage=0,action=-1,event=key,caption=label,sharedVoice=True,scriptSpeech=True))
            existing.add(key)
    _other_form_lines(store,identity,stages,result,direct)
    require(result,'没有可确认的语音，请刷新或检查外观资源')
    return result

# (Exact translated file, editor identity, audited motion references).
# The editable document is not proof of the voice actor.
_GUEST = {
    'formation_11216_1': ('LLC_zh-CN/PersonalityVoiceDlg/Voice_Gregor_Dawn_11216.json', '11216', [('11116', 16)]),
    '10SV-100': ('LLC_zh-CN/BattleSpeechBubbleDlg-a1c10p1.json', 'story_91064_Pin_BAppearance', (('10717', 10),)),
    '85SV-065_1': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '', (('11116', 16),)),
    'battle_endcommand_10216_1': ('LLC_zh-CN/PersonalityVoiceDlg/Voice_Faust_Dawn_10216.json', '10216', (('11116', 16),)),
    'battle_special_10316_1': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10316', (('11017', 10),)),
    'battle_special_10316_10': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10316', (('11116', 16),)),
    'battle_special_10316_3': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10316', (('11017', 11),)),
    'battle_special_10316_5': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10316', (('11017', 12),)),
    'battle_special_10316_9': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10316', (('11116', 11),)),
    'battle_special_10412_2': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10412', (('10113', 12), ('10113', 13))),
    'battle_special_10412_2-01': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '10412', (('10113', 12), ('10113', 13))),
    'battle_special_11017_10': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '11017', (('11116', 16),)),
    'battle_special_11017_2': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '11017', (('10316', 10),)),
    'battle_special_11017_4': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '11017', (('10316', 11),)),
    'battle_special_11017_6': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '11017', (('10316', 12),)),
    'battle_special_11017_9': ('LLC_zh-CN/BattleSpeechBubbleDlg.json', '11017', (('11116', 11),)),
}

def _guest_lines(store,identity,rows):
    import faust_dialogue as fd
    from types import SimpleNamespace
    targets=[]
    sources={}
    script_refs=None
    for row in rows:
        key=row['event']
        if row.get('scriptSpeech') and key in _SCRIPT_BUBBLES:
            sources[key]=_SCRIPT_BUBBLES[key]
            file,editor=sources[key]
            if not editor:
                if script_refs is None:script_refs=fd._script_captions()
                if any(owner==identity for owner,_,_ in script_refs.get((file,key),())):
                    sources[key]=(file,identity)
        elif identity in _PROFILES and key in _GUEST and (identity,row['action']) in _GUEST[key][2]:
            sources[key]=_GUEST[key][:2]
        else:continue
        targets.append(row)
    if not targets:return ''
    warning='部分演示台词无法核对，已隐藏。'
    lang=store.addon_root.parents[1]/'lang'
    cache={}
    try:
        catalog=store.catalog_snapshot()
        view=SimpleNamespace(root=store.root,addon_root=store.addon_root,catalog_snapshot=lambda:catalog)
        expected={k:Path(path).name for k,(path,_) in sources.items()
                  if path.startswith('LLC_zh-CN/BattleSpeechBubbleDlg')}
        misplaced=fd.misplaced_events(lang,expected)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):return warning
    missing=False
    for row in targets:
        key=row['event']
        file,editor=sources[key]
        try:
            require(key not in misplaced,'气泡来源冲突')
            if editor:
                if editor not in cache:
                    if editor.isdigit():
                        require(_matches(editor,catalog[0].get(editor)),'关联外观已变化')
                    cache[editor]=fd.files_for(view,editor,lang)
                _,_,docs,_,current,conflicts=cache[editor]
            else:
                items=json.loads(fd.existing(lang/file))['dataList']
                item,=[it for it in items if it.get('id')==key]
                docs={file:{key:item}}
                current,conflicts=fd.stock_texts(lang,docs,json.loads(fd.existing(lang/fd.LAYER) or b'{}'))
            require((file,key) not in conflicts,'汉化层冲突')
            text=current.get((file,key),docs[file][key]['dlg'])
            row.update(text=re.sub(r'</?color[^>]*>','',text),personal=(file,key) in current,
                       guest=True,editorId=editor,voiceLine='/PersonalityVoiceDlg/' in file,_file=file)
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            missing=True
    return warning if missing else ''

def _lines(store,identity,rows):
    extra=_guest_lines(store,identity,rows)
    return _own_lines(store,identity,[r for r in rows if not r.get('scriptSpeech')])+extra

def _own_lines(store,identity,rows):
    import faust_dialogue as fd
    if identity not in _PROFILES and not any(stage[6] for stage in fd._STORY_INDEX['looks'][identity]):
        return ''
    try:
        lang=store.addon_root.parents[1]/'lang'
        _,_,docs,_,current,conflicts=fd.files_for(store,identity,lang)
        bubbles={}
        ambiguous=set()
        for file,items in docs.items():
            if not file.startswith('LLC_zh-CN/BattleSpeechBubbleDlg'):continue
            for key,item in items.items():
                if key in bubbles or (file,key) in conflicts:
                    ambiguous.add(key)
                    continue
                text=current.get((file,key),item['dlg'])
                bubbles[key]=(re.sub(r'</?color[^>]*>','',text), (file,key) in current,file)
        for row in rows:
            if row['action']<=-2:
                key=row['event']
                files=_GALLERY[identity]
                file='LLC_zh-CN/PersonalityVoiceDlg/'+files[-2-row['action']][0]
                item=docs.get(file,{}).get(key)
                actual={n.rsplit('/',1)[1] for n,items in docs.items() if '/PersonalityVoiceDlg/' in n and key in items}
                expected={n for n,keys in files if key in keys}
                if item and (file,key) not in conflicts and actual==expected:
                    row.update(text=re.sub(r'</?color[^>]*>','',current.get((file,key),item['dlg'])),
                               personal=(file,key) in current,editorId=identity,_file=file,
                               caption=str(item.get('desc') or '')[:96])
                    if len(expected)>1:row['sharedVoice']=True
                else:ambiguous.add(key)
                continue
            if row['event'] in _GUEST and (identity,row['action']) in _GUEST[row['event']][2]:continue
            if row['event'] in bubbles and row['event'] not in ambiguous:
                row['text'],row['personal'],row['_file']=bubbles[row['event']]
                row['editorId']=identity
                shared=docs[row['_file']][row['event']].get('sharedOwners')
                if shared:row['sharedOwners']=shared
                if identity not in _PROFILES and row['event'] in _FORM_EVENTS:
                    filename=row['_file'].rsplit('/',1)[-1]
                    owners=_bubble_owners(fd,identity,filename,row['event'],store.catalog_snapshot()[0])
                    if owners:row['sharedOwners']=owners
                if row['event'] in fd._SHARED_LINES:
                    row['sharedOwners']=fd._SHARED_LINES[row['event']]['owners']
        return '部分气泡与其他汉化层冲突，已隐藏。' if conflicts or ambiguous else ''
    except (OSError,ValueError,KeyError,TypeError):
        return '气泡暂时无法核对，仍可试听录音。'

def _read_voice_times(filename,expected):
    try:
        raw=(Path(__file__).parent/'data'/filename).read_bytes()
        if hashlib.sha256(raw).hexdigest()==expected:
            return json.loads(raw)
    except (OSError,ValueError):
        pass
    return {}

_VOICE_TIMES=_read_voice_times('stock_voice_times.json','c1203a4bf6319433f7a87812bcbe99df2c834cacb2156343a0698928c418b0a9')
_PLAYER_TIMES=_read_voice_times('player_voice_times.json','4f9bfb75b9a807aeb3011f7e2b1887782af0512f20afba97a300846b0a8e31d9')
_LINK_TIMES=_read_voice_times('stock_link_times.json','a30a0104db9a522d50d46a74d8f77ff6d4de381e2bfc355b88ce0336c5b7c6a1')
_LINK_ROLE={'self':'本人','guest':'同伴','shared':'共用','unknown':'归属待核'}
_BRANCHES=_read_voice_times('player_branches.json','44d5875f830a3f1dfd731adaa4e2c9c46341d55e541451aa6202d5139f097c08')
_BRANCH_NAMES={'ready':'准备','start':'起手','fail':'失败分支','reload':'换弹','grab':'抓取','booster':'推进器'}

_SPEECH=_read_voice_times('speaker_events.json','db235283ce2e90d6f4248f8fe1f8417df250b4679cc8cf964c8926ecf8ff11cc')
_SCRIPT_SPEECH=_read_voice_times('script_speech.json','65ac5d75f93654f7385e374cbac25fed434567972c45fea8060d840184c109e3')
_SCRIPT_BUBBLES=_read_voice_times('script_bubbles.json','2b8a03d62139fb4fce2c38f0f9b56d2c07453494c092c1cc10c64ed4d5e32c6f')
for _speech_set in (*_SPEECH.values(),*_SCRIPT_SPEECH.values()):
    for _speech_key,(_bank,_caption) in _speech_set.items():
        if _bank in INDEX['pins'] and _bank[:-5]+'.assets.bank' in INDEX['pins']:
            INDEX['banks'].setdefault(_speech_key,_bank)

_UNBOUND_FORMS={
 "1503": [
  "story_1503_BlackThreadAppearance"
 ],
 "8153": [
  "story_8153_KimSatGat_ErodeAppearance"
 ],
 "8378": [
  "story_8378_Priest_BossAppearance"
 ],
 "1347": [
  "story_1347_Index_fatherAppearance"
 ],
 "1314": [
  "story_1314_Thumb_FatherAppearance"
 ],
 "8099": [
  "story_8099_MiddleFinger_RicardoAppearance",
  "story_8099_MiddleFinger_Ricardo_2Appearance"
 ],
 "8105": [
  "story_8105_AhabAppearance"
 ],
 "400025": [
  "story_400025_YiSang_KidAppearance"
 ],
 "400026": [
  "story_400026_Faust_KidAppearance"
 ],
 "400027": [
  "story_400027_Donquixote_KidAppearance"
 ],
 "400028": [
  "story_400028_Ryoshu_KidAppearance"
 ],
 "400029": [
  "story_400029_Meursault_KidAppearance"
 ],
 "400030": [
  "story_400030_Honglu_KidAppearance"
 ],
 "400031": [
  "story_400031_Heathcliff_KidAppearance"
 ],
 "400032": [
  "story_400032_Ishmael_KidAppearance"
 ],
 "400033": [
  "story_400033_Rodion_KidAppearance"
 ],
 "400034": [
  "story_400034_Sinclair_KidAppearance"
 ],
 "400035": [
  "story_400035_Outis_KidAppearance"
 ],
 "400036": [
  "story_400036_Gregor_KidAppearance"
 ],
 "30501": [
  "story_30501_Meursault_KimSatGatAwakenAppearance"
 ],
 "8173": [
  "story_8173_MaouHeathclif_Main2Appearance",
  "story_8173_MaouHeathclif_RideAppearance"
 ],
 "8106": [
  "story_8106_Ahab_AwakenAppearance",
  "story_8106_MobiDick_HeartAppearance"
 ]
}

def _speech_rows(rows,owner,stage):
    events=_SPEECH.get(owner)
    if not events:return
    existing={row['event'] for row in rows}
    for key,(bank,label) in events.items():
        if key in existing or INDEX['banks'].get(key)!=bank or key in INDEX['reference_only']:continue
        row=dict(stage=stage,action=-1,event=key,caption=label)
        if owner in _UNBOUND_FORMS and stage==0:row['sharedVoice']=True
        rows.append(row)

def _skill_index(catalog,identity,stages):
    """Only annotate a matching physical stage. Never authorize play or edit."""
    root=catalog.get(identity,{})
    if root.get('import_source') or root.get('missing_package_source'):return {}
    family=root.get('appearance_family') or {}
    if not isinstance(family,dict):return {}
    parent=str(family.get('parent_id',''))
    bindings=family.get('skill_bindings')
    if not parent.isdigit() or not isinstance(bindings,list):return {}
    tracks=root.get('stock_tracks') or []
    matched={}
    for t in tracks:
        pos=t.get('stage')
        if type(pos) is not int or pos<1 or pos not in stages:continue
        if sum(q.get('stage')==pos for q in tracks)!=1:continue
        for link in bindings:
            if not isinstance(link,dict) or link.get('appearance')!=t.get('look'):continue
            sid,did,d=[link.get(k)for k in ('source_id','donor_id','donor_detail')]
            if any(type(v) is not int or v<=0 for v in (sid,did,d)) or str(sid//100)!=parent:continue
            if not any(x==d and num>0 for x,num in t.get('voice_motions') or []):continue
            title,other=link.get('source_name'),link.get('donor_name')
            if not all(type(n) is str and n.strip() for n in (title,other)):continue
            matched.setdefault((pos,d),{})[(sid,did)]=[sid,did,title,other]
    return {k:list(v.values())for k,v in matched.items()}


def _mark_segments(snapshot,identity,items):
    """Annotate the existing selector. Never add a playable event or transfer a caption."""
    import faust_dialogue as fd
    stages={};branches={}
    if identity in _PROFILES:
        for pos,form in enumerate(_PROFILES[identity],1):
            info=(_LINK_TIMES.get(form['name']) or _PLAYER_TIMES.get(form['name'])
                  or _VOICE_TIMES.get(form['name']))
            if info and info['bundle']==form['bundle']:stages[pos]=info
            branch=_BRANCHES.get(form['name'])
            if branch and branch['bundle']==form['bundle']:branches[pos]=branch['parts']
    else:
        for t in snapshot[0][identity].get('stock_tracks') or []:
            look=t['look']
            contract=fd._STORY_INDEX['contracts'].get(look)
            info=(_LINK_TIMES.get(look[6:]) or _VOICE_TIMES.get(look[6:])) if look.startswith('story_') else None
            if info and contract and t.get('timelines') is not None and contract[0]==info['sst']:
                stages[t['stage']]=info
    skills=_skill_index(snapshot[0],identity,stages)
    ordered={}
    for index,row in enumerate(items):
        info=stages.get(row['stage'],{})
        hits=info.get('actions',{}).get(str(row['action']),{}).get(row['event'])
        if hits:
            label=' / '.join(f'第 {part+1} 段 {us/1000000:.3f} 秒' for part,us in hits)
            refs=skills.get((row['stage'],row['action']))
            if refs:row['skillRefs']=refs
            roles=branches.get(row['stage'],{})
            kinds={roles.get(f"{row['action']}/{part}") for part,_ in hits}
            if len(kinds)==1:
                kind=_BRANCH_NAMES.get(next(iter(kinds)))
                if kind:label=kind+' · '+label
            role=info.get('linked',{}).get(str(row['action']),{}).get(row['event'])
            if role in _LINK_ROLE:label+=' · 联动 · '+_LINK_ROLE[role]
            row['caption']=label+(' · '+row['caption'] if row.get('caption') else '')
            ordered.setdefault((row['stage'],row['action']),[]).append((index,hits[0],row))
    # Keep untimed entries, shared lines and other actions in their original positions.
    for group in ordered.values():
        for (index,_,_),(_,_,row) in zip(group,sorted(group,key=lambda entry:entry[1])):
            items[index]=row

# Physical actors with one model can still use different action groups.
# Use verified per-action information, never the current choice in a pool.
_ACTION_FORMS={
    ('11115_Outis_Middle_FatherAppearance','30eb3442d5f6162767be5ed53dcf5529cb2601f539286a4a139b88365f234559'):{
        **dict.fromkeys((7,8,9,10),'前三把剑'),
        **dict.fromkeys((11,12,13,15,16,17,24,37),'第四把剑'),
        14:'换剑',
    }
}


def _action_usage(identity,items):
    """Mark uses in this listing only. Paths are private and never sent."""
    forms=_PROFILES.get(identity,())
    groups={}
    for row in items:
        pos=row['stage']
        if pos<=0 or row['action']<=0:continue
        if pos<=len(forms):
            model=forms[pos-1]
            title=_ACTION_FORMS.get((model['name'],model['bundle']),{}).get(row['action'])
            if title:row['actionForm']=title
        if (not row.get('editorId') or not row.get('_file') or row.get('voiceLine')
                or row.get('referenceOnly') or not isinstance(row.get('text'),str)):continue
        key=(row['_file'],row['event'])
        groups.setdefault(key,[]).append(row)
    for group,rows in enumerate(groups.values(),1):
        if len(rows)<2 or len({r['text'] for r in rows})!=1:continue
        if len({(r['stage'],r['action']) for r in rows})!=len(rows):continue
        for r in rows:r['bubbleGroup']=group


def _listing(store,identity,*,details):
    """One coherent catalog snapshot. A paired model keeps its own text owner."""
    import faust_dialogue as fd
    from types import SimpleNamespace
    require(type(identity) is str,'未选择外观')
    snapshot=store.catalog_snapshot()
    view=SimpleNamespace(root=store.root,addon_root=store.addon_root,catalog_snapshot=lambda:snapshot)
    items=_view(view,identity)
    names={stage:model['name'].split('_',1)[-1].replace('Appearance','').replace('_',' ')
           for stage,model in enumerate(_PROFILES.get(identity,[]),1)}
    note=_lines(view,identity,items) if details else ''
    if details:_mark_segments(snapshot,identity,items)
    root=snapshot[0].get(identity) or {}
    for track in root.get('stock_tracks') or []:
        label=fd._STAGE_CAPTIONS.get(track['look'])
        if label and track['timelines'] is not None:names[track['stage']]=label
    child=root.get('audition_alternate')
    if child and identity not in _PROFILES:
        entry=snapshot[0].get(child)
        looks=fd._STORY_INDEX['looks']
        if (len(looks.get(identity,[]))==1 and len(looks.get(child,[]))==1 and child!=identity
            and fd._story_matches(entry,looks[child][0]) and any(t['look']==child and t['voice_motions']
            and t['timelines'] is not None for t in entry.get('stock_tracks',[]))):
            # Preserve child-only dialogue as action -1. Never transfer a
            # stage-zero shared row to a physical form.
            linked=[r for r in _view(view,child) if r['stage']==1]
            if linked:
                if details:
                    note+=_lines(view,child,linked)
                    _mark_segments(snapshot,child,linked)
                for row in linked:row['stage']=2
                items.extend(linked)
                names={1:root.get('name') or identity,2:entry.get('name') or child}
    if details:
        for row in items:
            key=row['event']
            if key in INDEX['reference_only']:row['referenceOnly']=True
            if key in _SHARED_VOICE:row['sharedVoice']=True
            if row['action']<=-2:row['voiceLine']=True
    if details:_action_usage(identity,items)
    return dict(items=items,note=note,forms=names,gallery=identity in _GALLERY)

def _match(store,body,*,details):
    require(type(body['stage']) is int and type(body['action']) is int and type(body['event']) is str,
            '动作参数无效')
    rows=_listing(store,body['identity'],details=details)['items']
    found=[r for r in rows if all(r[k]==body[k] for k in ('stage','action','event'))]
    require(len(found)==1,'动作与外观语音不匹配')
    return found[0]

def _play(store,identity,body,manager):
    global _active
    session=body['session']
    with _lock:
        require(_active is None,'另一条语音正在播放，请先停止')
        if session in _cancelled:return dict(stopped=True)
        _active=(session,None)
    proc=None
    try:
        _match(store,body,details=False)
        require(body['event'] not in INDEX['reference_only'],'此事件未测到声音，仅供查看')
        game=_game(store)
        with _lock:
            if session in _cancelled:return dict(stopped=True)
            proc=manager.spawn([sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve()),str(game),body['event']],
                task_id='stock-voice',stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            _active=(session,proc)
        try:code=proc.wait(timeout=_LIMITS.get(body['event'],18)+6)
        except subprocess.TimeoutExpired:
            manager.cancel(proc,reason='stock audition timeout')
            raise ValueError('播放超时，请检查音频设备')
        try:result=json.loads(proc.stdout.read(4096))
        except ValueError:raise ValueError('试听进程异常退出 · '+str(code))
        require(code==0 and 'error' not in result,result.get('error','试听失败'))
        return result
    finally:
        try:
            if proc is not None:
                if proc.poll() is None:manager.cancel(proc,reason='stock audition interrupted')
                proc.wait(timeout=5)
                proc.stdin.close()
                proc.stdout.close()
                manager.release(proc)
        finally:
            with _lock:_active=None

def handle(store,body,manager):
    require(type(body) is dict,'试听请求无效')
    op=body.get('operation')
    if op=='list' and set(body)=={'operation','identity'}:
        result=_listing(store,body['identity'],details=True)
        for row in result['items']:row.pop('_file',None)
        return result
    if op=='edit' and set(body)=={'operation','identity','stage','action','event','editorId'}:
        import faust_dialogue as fd
        row=_match(store,body,details=True)
        require(row.get('editorId') and row['editorId']==body['editorId'] and row.get('_file'),
                '台词来源已变更或未确认，无法编辑')
        return fd.edit(store,row['editorId'],manager.spawn,manager.release,focus=(row['_file'],row['event']))
    session=body.get('session')
    require(type(session) is str and re.fullmatch('[0-9a-f]{32}',session),'试听标识无效')
    if op=='stop' and set(body)=={'operation','session'}:return _stop(session)
    require(op=='play' and set(body)=={'operation','session','identity','stage','action','event'},'试听参数无效')
    return _play(store,body['identity'],body,manager)

_RESOURCE_ROW_BASELINE={}
def apply_resource_overrides(doc=None):
    import coin_actions as a
    if doc is None:doc=a._read_resource_override_doc()
    models=doc.get('models',{})
    for table in ('_PROFILES','_LINK_TIMES','_VOICE_TIMES','_PLAYER_TIMES','_BRANCHES'):
        table_obj=globals().get(table)
        if not isinstance(table_obj,dict):continue
        for key,value in list(table_obj.items()):
            rows=value if isinstance(value,list) else [value]
            for idx,row in enumerate(rows):
                if not isinstance(row,dict) or not isinstance(row.get('bundle'),str):continue
                name=row.get('name') or key
                canon=a._canonical_resource_name(name)
                rkey=(table,key,idx)
                if rkey not in _RESOURCE_ROW_BASELINE:
                    _RESOURCE_ROW_BASELINE[rkey]=(row.get('bundle'),
                        list(row['pair']) if isinstance(row.get('pair'),list) else None)
                base_bundle,base_pair=_RESOURCE_ROW_BASELINE[rkey]
                eff=models.get(canon)
                row['bundle']=eff['sha'] if eff else base_bundle
                if base_pair is not None:
                    row['pair']=list(eff['pair']) if eff else list(base_pair)

import coin_actions as _coin_actions
_coin_actions.apply_resource_overrides()

if __name__=='__main__':
    _player(Path(sys.argv[1]),sys.argv[2])
