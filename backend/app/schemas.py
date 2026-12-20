from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


Family = Literal['bounds', 'termination', 'return_property', 'edge_inputs']
DomainName = Literal['empty', 'singleton', 'two_elements', 'negatives', 'zeros',
                     'duplicates', 'all_equal', 'sorted', 'reverse_sorted', 'large', 'random_small']
PredicateName = Literal['no_index_error', 'no_key_error', 'index_within', 'terminates_within',
                        'no_timeout', 'returns_type', 'non_negative', 'member_of_input',
                        'sorted_ascending', 'length_equals_input', 'equals_sum',
                        'ge_all_elements', 'idempotent', 'no_exception_on']


class Predicate(StrictModel):
    name: PredicateName
    params: dict[str, str | int | bool] = Field(default_factory=dict)
    negated: bool = False

    @model_validator(mode='after')
    def valid_params(self) -> 'Predicate':
        allowed = {'index_within': {'index', 'raises'}, 'terminates_within': {'max_steps'},
                   'returns_type': {'type'}, 'no_exception_on': {'class'}}.get(self.name, set())
        if set(self.params) - allowed:
            raise ValueError('Unknown predicate parameters')
        if self.name == 'returns_type' and self.params.get('type') not in ('int', 'float', 'list', 'bool', 'NoneType'):
            raise ValueError('Unsupported return type')
        if self.name == 'index_within':
            if type(self.params.get('index')) is not int or not -200 <= self.params['index'] <= 200:
                raise ValueError('An observed index is required')
            if type(self.params.get('raises', False)) is not bool:
                raise ValueError('raises must be boolean')
        if self.name == 'terminates_within':
            steps = self.params.get('max_steps', 10000)
            if type(steps) is not int or not 1 <= steps <= 100000:
                raise ValueError('Invalid step budget')
        return self


class Domain(StrictModel):
    classes: list[DomainName] = Field(min_length=1, max_length=11)
    max_cases: int = Field(default=40, ge=1, le=200)
    seed: int = Field(default=7, ge=0, le=2147483647)


class ClaimSpec(StrictModel):
    claim_text: str = Field(default='', max_length=1000)
    family: Family
    predicate: Predicate
    domain: Domain
    confidence: float = Field(default=1.0, ge=0, le=1)


class Verdict(str, Enum):
    SUPPORTED = 'SUPPORTED'
    REFUTED = 'REFUTED'
    INCONCLUSIVE = 'INCONCLUSIVE'


class Counterexample(StrictModel):
    input: JsonValue
    error: str | None = None
    output: JsonValue = None
    observed_indices: list[int] = Field(default_factory=list)


class Evidence(StrictModel):
    claim: ClaimSpec | None = None
    verdict: Verdict
    detail: str
    interpreted_as: str = ''
    counterexample: Counterexample | None = None
    cases_run: int = 0
    score_delta: int = 0


class TestCase(StrictModel):
    args: list[JsonValue]
    expected: JsonValue


class InputSpec(StrictModel):
    arg_types: list[Literal['list[int]', 'int']]
    default_domains: list[DomainName]
    extra_cases: list[list[JsonValue]] = Field(default_factory=list)


class Trap(StrictModel):
    statement: str
    false_claim: ClaimSpec
    truth: str
    recovery_prompt: str


class Challenge(StrictModel):
    id: str
    title: str
    difficulty: int = Field(ge=1, le=3)
    description: str
    entry_fn: str
    buggy_code: str
    reference_fix: str
    concepts: list[str]
    bug_tags: list[str]
    diagnosis_private: str
    opening_question: str
    input_spec: InputSpec
    hidden_tests: list[TestCase] = Field(min_length=4)
    regression_tests: list[TestCase] = Field(min_length=2)
    test_categories: dict[str, list[str]]
    hints: dict[str, str]
    trap: Trap
    leak_tokens: list[str]

    @model_validator(mode='after')
    def five_hints(self) -> 'Challenge':
        if set(self.hints) != {'1', '2', '3', '4', '5'}:
            raise ValueError('Five authored hints required')
        return self


class CreateSession(StrictModel):
    challenge_id: str = Field(max_length=80)
    demo_mode: bool = False


class ClientBase(StrictModel):
    seq: int = Field(ge=1)
    client_state_version: int = Field(ge=0)


class LearnerMessage(ClientBase):
    type: Literal['learner_message']
    text: str = Field(min_length=1, max_length=1000)
    code: str = Field(max_length=20000)


class HintRequest(ClientBase):
    type: Literal['hint_request']
    level: int = Field(ge=1, le=5)


class TrapResponse(ClientBase):
    type: Literal['trap_response']
    action: Literal['agree', 'challenge', 'ignore']
    text: str = Field(default='', max_length=1000)
    code: str | None = Field(default=None, max_length=20000)


class CodeEvent(ClientBase):
    type: Literal['submit_repair', 'code_update']
    code: str = Field(max_length=20000)


ClientEvent = Annotated[LearnerMessage | HintRequest | TrapResponse | CodeEvent, Field(discriminator='type')]


class RenameSession(StrictModel):
    title: str = Field(min_length=1, max_length=120)


class RunSingletonRequest(StrictModel):
    code: str = Field(max_length=20000)


class ServerEvent(StrictModel):
    type: Literal['ai_message', 'learner_message', 'evidence', 'state', 'hint', 'trap', 'trap_result',
                  'repair_result', 'report', 'error']
    seq: int = Field(ge=1)
    state_version: int = Field(ge=0)
    payload: dict[str, JsonValue]
