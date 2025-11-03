from intbase import InterpreterBase, ErrorType
from brewparse import parse_program

NIL = object()

class Interpreter(InterpreterBase):

    def __init__(self, console_output=True, inp=None, trace_output=False):
        super().__init__(console_output, inp) 

    def run(self, program):

        # generate Abstract Syntax Tree based on program. second argument True to produce a diagram of the AST
        # starts on root node, which is program node
        self.ast = parse_program(program, False)

        # python stack for scoping. will be a list of dictionaries, where key = variable name and value = variable value
        self.variable_map = []

        # get main function
        main_node = self.get_function_node("main", 0)

        # run main function
        self.call_function_and_return(main_node)

    # given a program node, go through its list of functions to get a function with a certain name
    def get_function_node(self, function_name, arg_count):

        for node in self.ast.dict["functions"]:
            if node.get("name") == function_name and len(node.dict["args"]) == arg_count:
                return node
            
        # if you made it here, there is no function with that name
        super().error(ErrorType.NAME_ERROR, "Function with this name was not found")
            

    # run a statement by checking if it's a variable definition, assignment, or function call, and calling its respective function
    def run_statement(self, statement_node):

        elem_type = statement_node.elem_type

        # vardef case
        if elem_type == "vardef":
            return self.run_statement_vardef(statement_node)

        # assignment case
        elif elem_type == "=":
            return self.run_statement_assignment(statement_node)

        # function call case
        elif elem_type == "fcall":
            return self.run_statement_fcall(statement_node)

        # if statement case
        elif elem_type == "if":
            return self.run_statement_if(statement_node)

        # while statement case
        elif elem_type == "while":
            return self.run_statement_while(statement_node)

        # return statement case
        elif elem_type == "return":
            return self.run_statement_return(statement_node)
        
        return None


    # if it's a variable definition statement, add it to the variable map
    def run_statement_vardef(self, statement_node):

        var_name = statement_node.dict["name"]

        # if the variable name already exists, return error
        if var_name in self.variable_map[-1].keys():
            super().error(ErrorType.NAME_ERROR, "Variable defined more than once")

        # add new variable to the variable map, with initial value of None
        self.variable_map[-1][var_name] = None

        return None


    # if it's an assignment statement, update variable map with new value
    def run_statement_assignment(self, statement_node):

        var_name = statement_node.dict["var"]

        # if the variable name is not defined yet, it's an error
        if var_name not in self.variable_map[-1].keys():
            super().error(ErrorType.NAME_ERROR, "Variable name not defined")

        # compute new value
        new_value = self.evaluate_expression(statement_node.dict["expression"])

        # assign new value to variable
        self.variable_map[-1][var_name] = new_value

        return None


    # if it's a function call, call that function and return its value
    def run_statement_fcall(self, statement_node):
        return self.call_function_and_return(statement_node)
    

    def run_statement_if(self, statement_node):
        condition_answer = self.evaluate_expression(statement_node.dict["condition"])
        if condition_answer:
            for statement in statement_node.dict["statements"]:
                return_value = self.run_statement(statement)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

        else:
            if statement_node.dict["else_statements"] == None:
                return None

            for statement in statement_node.dict["else_statements"]:
                return_value = self.run_statement(statement)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

        return None



    def run_statement_while(self, statement_node):
        condition_answer = self.evaluate_expression(statement_node.dict["condition"])
        while condition_answer:
            for statement in statement_node.dict["statements"]:
                return_value = self.run_statement(statement)
                if return_value is not None and statement.elem_type != "fcall":
                    return return_value

            condition_answer = self.evaluate_expression(statement_node.dict["condition"])

        return None


    def run_statement_return(self, statement_node):

        if statement_node.dict["expression"] is None:
            return NIL

        return_value = self.evaluate_expression(statement_node.dict["expression"])
        return return_value




    # returns the value of the evaluated expression
    def evaluate_expression(self, expression_node):
        
        elem_type = expression_node.elem_type

        if elem_type == "fcall":
            return self.call_function_and_return(expression_node)

        elif elem_type == "qname":
            var_name = expression_node.dict["name"]
            return self.evaluate_expression_qname(var_name)
        
        elif elem_type == "string":
            return expression_node.dict["val"]
        
        elif elem_type == "int":
            return expression_node.dict["val"]

        elif elem_type == "bool":
            return expression_node.dict["val"]
    
                        
        elif elem_type == "nil":
            return NIL
    

        else:

            op1 = self.evaluate_expression(expression_node.dict["op1"])
            op2 = self.evaluate_expression(expression_node.dict["op2"])

            return self.evaluate_expression_binaryoperator(elem_type, op1, op2)
    
    # return the result of the integer addition or subtraction
    def evaluate_expression_binaryoperator(self, elem_type, op1, op2):

        if elem_type == "+":
            # isinstance(x, int) will return true if x is a bool. so, also need to check that it's not a bool.
            if isinstance(op1, int) and isinstance(op2, int) and not isinstance(op1, bool) and not isinstance(op2, bool):
                return op1 + op2
            
            elif isinstance(op1, str) and isinstance(op2, str):
                return op1 + op2
            
            else:
                super().error(ErrorType.TYPE_ERROR, "+ operand are not both int or both string") 
    
        elif elem_type == "-":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "- operand is not an int") 

            return op1 - op2
        
        elif elem_type == "*":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "* operand is not an int") 

            return op1 * op2
        
        elif elem_type == "/":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "/ operand is not an int") 

            return op1 // op2
        
        elif elem_type == "<":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "< operand is not an int") 

            return op1 < op2
        
        elif elem_type == "<=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "<= operand is not an int") 

            return op1 <= op2
        
        elif elem_type == ">":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "> operand is not an int") 

            return op1 > op2
        
        elif elem_type == ">=":
            if not isinstance(op1, int) or not isinstance(op2, int) or isinstance(op1, bool) or isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, ">= operand is not an int") 

            return op1 >= op2
        
        elif elem_type == "==":

            if (op1 is NIL and op2 is NIL):
                return True
            if (op1 is NIL or op2 is NIL):
                return False

            if type(op1) != type(op2):
                return False
                # super().error(ErrorType.TYPE_ERROR, "== operands do not have the same types") 

            return op1 == op2
        
        elif elem_type == "!=":

            if (op1 is NIL and op2 is NIL):
                return False
            if (op1 is NIL or op2 is NIL):
                return True

            if type(op1) != type(op2):
                return False
                #super().error(ErrorType.TYPE_ERROR, "!= operands do not have the same types") 

            return op1 != op2
        
        elif elem_type == "&&":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                return False
                # super().error(ErrorType.TYPE_ERROR, "&& operands are not bool") 

            return op1 and op2
        
        elif elem_type == "||":
            if not isinstance(op1, bool) or not isinstance(op2, bool):
                super().error(ErrorType.TYPE_ERROR, "|| operands are not bool") 

            return op1 or op2


    # return the value of this variable
    def evaluate_expression_qname(self, var_name):

        if var_name not in self.variable_map[-1].keys():
            super().error(ErrorType.NAME_ERROR, "Variable name not defined")

        return self.variable_map[-1][var_name]
    

    # given a function node, call a function, and return its value. if the function has no return type, then return None.
    def call_function_and_return(self, function_node):

        return_value = None

        function_name = function_node.dict["name"]

        if function_name == "print":
            return self.custom_function_print(function_node)

        elif function_name == "inputi":
            
            return self.custom_function_inputi(function_node)
        
        elif function_name == "inputs":
            
            return self.custom_function_inputs(function_node)


        # calling a function that's not print or inputi
        new_variable_map = {}


        function_node_2 = self.get_function_node(function_node.dict["name"], len(function_node.dict["args"]))

        # add arguments to the variable map
        for i, arg in enumerate(function_node_2.dict["args"]):
            new_variable_map[arg.dict["name"]] = self.evaluate_expression(function_node.dict["args"][i])

        self.variable_map.append(new_variable_map)


        # print(self.variable_map)
        for statement_node in function_node_2.dict["statements"]:

            return_value = self.run_statement(statement_node)
            if (return_value is not None and statement_node.elem_type != "fcall"):
                self.variable_map.pop()
                return return_value
            
        self.variable_map.pop()
        
        return NIL
    

    def custom_function_print(self, print_node):

        print_string = ""

        for i in print_node.dict["args"]:

            string_part = self.evaluate_expression(i)

            if (string_part is NIL):
                return NIL

            # if it's a bool (stored as True or False in python), we want to print it out in lowercase as true or false
            if (isinstance(string_part, bool)): 
                print_string += str(self.evaluate_expression(i)).lower()

            # otherwise, just print out the normal string version
            else:
                print_string += str(self.evaluate_expression(i))
        
        super().output(print_string)

        return NIL

    
    def custom_function_inputi(self, inputi_node):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputi_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputi_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputi_node.dict["args"][0]))
        
        user_input = super().get_input()

        return int(user_input)
    
    def custom_function_inputs(self, inputs_node):

        # if there is more than 1 prompt, it's undefined behavior, so throw error
        if len(inputs_node.dict["args"]) > 1:
            super().error(ErrorType.NAME_ERROR, "No inputi() function found that takes > 1 parameter")

        # if there is 1 prompt, print it out
        if len(inputs_node.dict["args"]) == 1:
            super().output(self.evaluate_expression(inputs_node.dict["args"][0]))
        
        user_input = super().get_input()

        return user_input


if __name__ == "__main__":
    program = """
def foo() { 
 print("hello");
 /* no explicit return command */
}

def bar() {
  return;  /* no return value specified */
}

def main() {
   var val;
   val = nil;
   if (foo() == val && bar() == nil) { print("this should print!"); }
}


            """
    interpreter = Interpreter()
    interpreter.run(program)
