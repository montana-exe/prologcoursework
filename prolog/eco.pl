:- encoding(utf8).
:- use_module(library(http/json)).
:- use_module(library(lists)).
:- initialization(main, main).

% Учебная выдержка. СанПиН 1.2.3685-21, разделы I, III, IV.
% Среда, код, наименование, ориентир, вид ограничения, проверяемая гипотеза, мера.
sub(air,no2,'Диоксид азота',0.2,'ПДК м.р.','Автотранспорт','Сопоставить замер с потоком машин, проверить режим движения').
sub(air,so2,'Диоксид серы',0.5,'ПДК м.р.','Котельная','Проверить топливо и работу газоочистки').
sub(water,no3,'Нитраты',45,'ПДК','Поверхностный сток','Проверить защиту водозабора и эффективность удаления нитратов').
sub(water,cl,'Хлориды',350,'ПДК','Солевой сток','Проверить приток минерализованной воды и режим обессоливания').
sub(soil,pb,'Свинец',32,'ОДК','Дорожная пыль','Оконтурить участок и оценить необходимость рекультивации').
sub(soil,hg,'Ртуть',2.1,'ПДК','Промышленные отходы','Организовать лабораторное обследование участка специалистами').

parent(air,sample). parent(water,sample). parent(soil,sample).
slot(sample,control,'Назначить повторный отбор пробы').
slot(air,control,'Повторить измерение за 20–30 минут').
slot(air,unit,'мг/м³'). slot(water,unit,'мг/дм³'). slot(soil,unit,'мг/кг').
slot(air,name,'Воздух'). slot(water,name,'Питьевая вода'). slot(soil,name,'Песчаная почва').
inherit(F,K,V) :- (slot(F,K,X) -> V=X ; parent(F,P), inherit(P,K,V)).

% Локальные координаты в км, текущий срез синхронный внутри среды.
point(a1,air,'Северная развязка','Транспортная',1,4,0.28,0.31).
point(a2,air,'Зелёный квартал','Жилая',5,4,0.12,0.16).
point(a3,air,'Тепловой узел','Промышленная',3,1,0.18,0.64).
point(w1,water,'Скважина № 1','Пригородная',1,1,54,112).
point(w2,water,'Резервуар № 2','Жилая',5,1,18,140).
point(w3,water,'Водозабор № 3','Санитарная',3,5,39,270).
point(s1,soil,'Участок у депо','Транспортная',2,1,32,0.63).
point(s2,soil,'Лесопарк','Рекреационная',4,5,9,0.21).
point(s3,soil,'Восточный склон','Промышленная',6,2,68,2.52).

catalog(R) :-
    point(I,M,N,Z,X,Y,A,B), inherit(M,name,T), inherit(M,unit,U),
    findall(_{id:C,name:L,limit:D,kind:K,source:S,action:W},sub(M,C,L,D,K,S,W),Subs),
    R=_{id:I,medium:M,title:T,name:N,zone:Z,x:X,y:Y,unit:U,values:[A,B],subs:Subs}.

% Продукции. Одно и то же описание для двух направлений вывода.
rule(r1,[above],excess).
rule(r2,[excess,double],urgent).
rule(r3,[excess],check).
rule(r4,[within,near],watch).
rule(r5,[within,predicted],watch).
rule(r6,[within,combined],watch).
rule(r7,[watch],check).
rule(r8,[within,low,quiet,isolated],normal).
rule(r9,[excess,rising],growth).
rule(r10,[excess,other],multiple).
rule(r11,[excess,air],wind).
rule(r12,[excess,water],lab).
rule(r13,[excess,soil],grid).
rule(r14,[multiple],urgent).

forward(F,Out) :-
    findall(H,(rule(_,Body,H),subset(Body,F)),New),
    append(F,New,All), sort(All,S),
    (S==F -> Out=S ; forward(S,Out)).

prove(F,H,_,[]) :- memberchk(H,F), !.
prove(F,H,Seen,Steps) :-
    \+ memberchk(H,Seen), rule(Id,Body,H),
    maplist(prove_one(F,[H|Seen]),Body,Parts),
    append(Parts,Flat), append(Flat,[Id],Steps).
prove_one(F,S,H,P) :- prove(F,H,S,P).
flag(Test,A,B,V) :- (call(Test) -> V=A ; V=B).
status(F,urgent) :- memberchk(urgent,F), !.
status(F,excess) :- memberchk(excess,F), !.
status(F,watch) :- memberchk(watch,F), !.
status(F,normal) :- memberchk(normal,F).
action(check,M,_,S) :- inherit(M,control,S).
action(excess,_,C,S) :- sub(_,C,_,_,_,_,S).
action(urgent,_,_,'Передать сигнал ответственному вне очереди').
action(wind,_,_,'Сопоставить посты по направлению ветра').
action(lab,_,_,'Подтвердить состав независимым лабораторным анализом').
action(grid,_,_,'Уточнить границы по сетке дополнительных проб').
action(growth,_,_,'Сократить интервал наблюдения').
action(multiple,_,_,'Проверить оба компонента в одной контрольной серии').
action(normal,_,_,'Продолжить плановое наблюдение').

assess(D,R) :-
    atom_string(I,D.id), point(I,M,_,_,_,_,_,_),
    atom_string(C,D.code), sub(M,C,_,L,_,Source,_),
    sub(M,C2,_,L2,_,_,_), C2\=C,
    A=D.value, B=D.second, P=D.prev, Q=D.forecast,
    maplist(nonneg,[A,B,P,Q]),
    K is A/L, K2 is B/L2, Sum is K+K2, Exact is rationalize(A) rdiv rationalize(L) + rationalize(B) rdiv rationalize(L2),
    flag(A>L,above,within,F1), flag(K>=2,double,single,F2),
    flag(rationalize(A)*5>=4*rationalize(L),near,low,F3), flag(Q>L,predicted,quiet,F4),
    flag(Exact>=3 rdiv 2,combined,isolated,F5), flag(A>P,rising,not_rising,F6),
    flag(B>L2,other,alone,F7),
    Facts=[M,F1,F2,F3,F4,F5,F6,F7],
    forward(Facts,All), status(All,Level), once(prove(Facts,Level,[],Proof)),
    findall(S,(member(H,All),action(H,M,C,S)),Actions),
    findall(Id,(rule(Id,Body,_),subset(Body,All)),Ids),
    (A>L -> Hyp=Source ; Hyp='Нет основания'),
    R=_{level:Level,k:K,sum:Sum,source:Hyp,actions:Actions,proof:Proof,
        facts:Facts,rules:Ids,derived:All}.
nonneg(X) :- number(X), X>=0.
main :-
    set_stream(user_input,encoding(utf8)), set_stream(user_output,encoding(utf8)),
    json_read_dict(current_input,D),
    (get_dict(batch,D,B) -> maplist(assess,B,Out) ; findall(R,catalog(R),Out)),
    json_write_dict(current_output,Out,[width(0)]).


