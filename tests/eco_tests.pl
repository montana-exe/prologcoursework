:- consult('../prolog/eco.pl').
:- begin_tests(eco).
test(inherit) :- inherit(soil,control,'Назначить повторный отбор пробы').
test(override,[fail]) :- inherit(air,control,'Назначить повторный отбор пробы').
test(recursion) :- once(prove([above,other],urgent,[],[r1,r10,r14])).
test(unknown,[fail]) :- prove([within],excess,[],_).
test(closure) :- forward([above,double],A), forward(A,A).
test(unique) :- findall(I,point(I,_,_,_,_,_,_,_),L),sort(L,S),length(S,9),length(L,9).
test(coverage) :- forall(point(_,M,_,_,_,_,_,_),
    (findall(C,sub(M,C,_,_,_,_,_),Cs),length(Cs,2))).
test(negative,[fail]) :- assess(_{id:"a1",code:"no2",value: -1,second:0,prev:0,forecast:0},_).
test(mismatch,[fail]) :- assess(_{id:"a1",code:"pb",value:1,second:0,prev:0,forecast:0},_).
:- end_tests(eco).
